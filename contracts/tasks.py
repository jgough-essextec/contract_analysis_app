"""
Celery tasks for background processing of contracts.
"""
from celery import shared_task
from django.utils import timezone
import logging

from .models import Contract, QuestionTemplate, ContractAnswer
from .services.docling_parser import DoclingParser
from .services.vector_service import VectorService
from .services.rag_service import RAGService

logger = logging.getLogger(__name__)


@shared_task
def process_uploaded_contract(contract_id):
    """
    Background task to process uploaded contract:
    1. Parse with Docling
    2. Generate embeddings
    3. Store in Milvus
    4. Answer default questions
    """
    try:
        contract = Contract.objects.get(id=contract_id)
        logger.info(f"Starting processing for contract {contract_id}: {contract.title}")

        # Update status to processing
        contract.status = 'processing'
        contract.save()

        # Parse document
        parser = DoclingParser()
        parsed_data = parser.parse_document(contract.file.path)

        # Store parsed content
        contract.raw_text = parsed_data['raw_text']
        contract.formatted_content = parsed_data['formatted_content']
        contract.save()

        # Chunk text and generate embeddings
        chunks = parser.chunk_text(parsed_data['raw_text'])

        # Store embeddings in Milvus
        vector_service = VectorService()
        vector_service.store_contract_embeddings(contract_id, chunks)

        # Answer all active question templates
        rag_service = RAGService()
        active_questions = QuestionTemplate.objects.filter(is_active=True)

        for question_template in active_questions:
            result = rag_service.answer_template_question(contract_id, question_template)

            ContractAnswer.objects.create(
                contract=contract,
                question_template=question_template,
                answer_text=result['answer'],
                confidence_score=result.get('confidence'),
                source_chunks=result.get('sources', [])
            )

        # Update status to completed
        contract.status = 'completed'
        contract.parsed_at = timezone.now()
        contract.save()

        logger.info(f"Successfully processed contract {contract_id}")
        return True

    except Contract.DoesNotExist:
        logger.error(f"Contract {contract_id} not found")
        return False
    except Exception as e:
        logger.error(f"Error processing contract {contract_id}: {str(e)}")

        # Update status to failed
        try:
            contract = Contract.objects.get(id=contract_id)
            contract.status = 'failed'
            contract.save()
        except:
            pass

        return False


@shared_task
def process_new_question_for_all_contracts(question_template_id):
    """
    When new question added, process all existing contracts
    """
    try:
        question_template = QuestionTemplate.objects.get(id=question_template_id)
        contracts = Contract.objects.filter(status='completed')

        logger.info(f"Processing new question '{question_template.question_text}' for {contracts.count()} contracts")

        rag_service = RAGService()
        processed_count = 0

        for contract in contracts:
            try:
                result = rag_service.answer_template_question(
                    contract.id,
                    question_template
                )

                ContractAnswer.objects.create(
                    contract=contract,
                    question_template=question_template,
                    answer_text=result['answer'],
                    confidence_score=result.get('confidence'),
                    source_chunks=result.get('sources', [])
                )
                processed_count += 1
            except Exception as e:
                logger.error(f"Error processing question for contract {contract.id}: {str(e)}")

        logger.info(f"Processed question for {processed_count} contracts")
        return processed_count

    except QuestionTemplate.DoesNotExist:
        logger.error(f"QuestionTemplate {question_template_id} not found")
        return 0
    except Exception as e:
        logger.error(f"Error processing new question: {str(e)}")
        return 0


@shared_task
def cleanup_old_queries(days_to_keep=30):
    """
    Periodic task to clean up old query history
    """
    from datetime import timedelta
    from .models import QueryHistory

    cutoff_date = timezone.now() - timedelta(days=days_to_keep)
    deleted_count = QueryHistory.objects.filter(created_at__lt=cutoff_date).delete()[0]

    logger.info(f"Deleted {deleted_count} old queries")
    return deleted_count