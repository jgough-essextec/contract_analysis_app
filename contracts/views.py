from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import ensure_csrf_cookie
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
import json
import logging

from .models import Contract, QuestionTemplate, ContractAnswer, QueryHistory
from .forms import ContractUploadForm, QuestionTemplateForm, QueryForm
from .tasks import process_uploaded_contract, process_new_question_for_all_contracts
from .services.rag_service import RAGService

logger = logging.getLogger(__name__)


def contract_list(request):
    """Display all contracts with basic info."""
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('q', '')

    # Base queryset
    contracts = Contract.objects.all()

    # Apply filters
    if status_filter:
        contracts = contracts.filter(status=status_filter)

    if search_query:
        contracts = contracts.filter(
            Q(title__icontains=search_query) |
            Q(file_name__icontains=search_query)
        )

    # Order by uploaded date
    contracts = contracts.order_by('-uploaded_at')

    # Pagination
    paginator = Paginator(contracts, 20)  # Show 20 contracts per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'status_filter': status_filter,
        'search_query': search_query,
        'status_choices': Contract.STATUS_CHOICES,
    }

    return render(request, 'contracts/list.html', context)


def contract_upload(request):
    """Handle file upload and initiate processing."""
    if request.method == 'POST':
        form = ContractUploadForm(request.POST, request.FILES)
        if form.is_valid():
            # Save the contract
            contract = form.save()

            # Trigger background processing
            process_uploaded_contract.delay(contract.id)

            messages.success(
                request,
                f'Contract "{contract.title}" uploaded successfully! Processing will begin shortly.'
            )

            # Redirect to contract detail
            return redirect('contracts:contract_detail', contract_id=contract.id)
    else:
        form = ContractUploadForm()

    return render(request, 'contracts/upload.html', {'form': form})


def contract_detail(request, contract_id):
    """
    Display contract with:
    - Formatted text content
    - Default question answers
    - Query history
    """
    contract = get_object_or_404(Contract, id=contract_id)

    # Get answered questions
    answers = contract.answers.select_related('question_template').order_by('question_template__order')

    # Get recent query history
    query_history = contract.queries.all()[:20]

    # Initialize query form
    query_form = QueryForm()

    context = {
        'contract': contract,
        'answers': answers,
        'query_history': query_history,
        'query_form': query_form,
    }

    return render(request, 'contracts/detail.html', context)


@require_POST
@ensure_csrf_cookie
def query_contract(request, contract_id):
    """
    AJAX endpoint for asking questions
    Returns JSON with answer and sources
    """
    try:
        contract = get_object_or_404(Contract, id=contract_id)

        # Check if contract is processed
        if contract.status != 'completed':
            return JsonResponse({
                'success': False,
                'error': 'Contract is not yet processed. Please wait for processing to complete.'
            }, status=400)

        # Parse JSON body
        data = json.loads(request.body)
        question = data.get('question', '').strip()

        if not question:
            return JsonResponse({
                'success': False,
                'error': 'Please provide a question.'
            }, status=400)

        # Use RAG service to get answer
        rag_service = RAGService()
        result = rag_service.query_contract(contract_id, question)

        # Save to query history
        QueryHistory.objects.create(
            contract=contract,
            question=question,
            answer=result['answer'],
            context_used=result['sources']
        )

        return JsonResponse({
            'success': True,
            'data': {
                'answer': result['answer'],
                'sources': result['sources'],
                'confidence': result.get('confidence', 0)
            }
        })

    except Exception as e:
        logger.error(f"Error in query_contract: {str(e)}")
        return JsonResponse({
            'success': False,
            'error': 'An error occurred while processing your question.'
        }, status=500)


def question_list(request):
    """Display all question templates."""
    questions = QuestionTemplate.objects.all()

    context = {
        'questions': questions,
    }

    return render(request, 'contracts/questions.html', context)


def add_question(request):
    """Add new question template and process all contracts."""
    if request.method == 'POST':
        form = QuestionTemplateForm(request.POST)
        if form.is_valid():
            question = form.save()

            # Count completed contracts
            completed_contracts = Contract.objects.filter(status='completed').count()

            if completed_contracts > 0:
                # Trigger background task to answer for all contracts
                process_new_question_for_all_contracts.delay(question.id)

                messages.success(
                    request,
                    f'Question added successfully! Processing {completed_contracts} contracts in the background.'
                )
            else:
                messages.success(request, 'Question added successfully!')

            return redirect('contracts:question_list')
    else:
        form = QuestionTemplateForm()

    return render(request, 'contracts/add_question.html', {'form': form})


def edit_question(request, question_id):
    """Edit existing question template."""
    question = get_object_or_404(QuestionTemplate, id=question_id)

    if request.method == 'POST':
        form = QuestionTemplateForm(request.POST, instance=question)
        if form.is_valid():
            form.save()
            messages.success(request, 'Question updated successfully!')
            return redirect('contracts:question_list')
    else:
        form = QuestionTemplateForm(instance=question)

    return render(request, 'contracts/edit_question.html', {
        'form': form,
        'question': question
    })


def delete_question(request, question_id):
    """Delete question template."""
    question = get_object_or_404(QuestionTemplate, id=question_id)

    if request.method == 'POST':
        question.delete()
        messages.success(request, 'Question deleted successfully!')
        return redirect('question_list')

    return render(request, 'contracts/delete_question.html', {'question': question})


def processing_status(request, contract_id):
    """
    AJAX endpoint to check contract processing status.
    Used for polling during upload.
    """
    contract = get_object_or_404(Contract, id=contract_id)

    return JsonResponse({
        'status': contract.status,
        'is_complete': contract.status == 'completed',
        'is_failed': contract.status == 'failed'
    })
