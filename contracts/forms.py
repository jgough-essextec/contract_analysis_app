"""
Forms for the contracts application.
"""
from django import forms
from django.core.exceptions import ValidationError
from .models import Contract, QuestionTemplate
import magic
import os


class ContractUploadForm(forms.ModelForm):
    """Form for uploading contract documents."""

    class Meta:
        model = Contract
        fields = ['title', 'file']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Enter contract title'
            }),
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': '.pdf,.docx,.txt'
            })
        }

    def clean_file(self):
        """Validate uploaded file."""
        file = self.cleaned_data.get('file')

        if not file:
            raise ValidationError('Please select a file to upload.')

        # Check file size (max 50MB)
        max_size = 50 * 1024 * 1024  # 50MB in bytes
        if file.size > max_size:
            raise ValidationError(f'File size must be less than 50MB. Current size: {file.size / 1024 / 1024:.2f}MB')

        # Check file type using python-magic
        allowed_types = {
            'application/pdf': ['.pdf'],
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
            'text/plain': ['.txt'],
            'application/octet-stream': ['.pdf', '.docx', '.txt']  # Generic binary type
        }

        # Get file extension
        ext = os.path.splitext(file.name)[1].lower()
        allowed_extensions = ['.pdf', '.docx', '.txt']

        # First check if extension is valid
        if ext not in allowed_extensions:
            raise ValidationError(f'Invalid file extension {ext}. Allowed types: PDF, DOCX, TXT')

        # Read first chunk for magic number detection
        file_chunk = file.read(1024)
        file.seek(0)  # Reset file pointer

        mime = magic.Magic(mime=True)
        detected_type = mime.from_buffer(file_chunk)

        # If detected type is not in allowed types, but extension is valid, we'll accept it
        if detected_type not in allowed_types:
            # For DOCX files that are detected as application/octet-stream or other generic types
            if ext in allowed_extensions:
                # Trust the file extension for these cases
                pass
            else:
                raise ValidationError(f'Unsupported file type: {detected_type}. Allowed types: PDF, DOCX, TXT')
        else:
            # Verify extension matches the detected type
            if ext not in allowed_types[detected_type]:
                raise ValidationError(f'File extension {ext} does not match detected type {detected_type}')

        return file

    def save(self, commit=True):
        """Save the contract with additional metadata."""
        contract = super().save(commit=False)

        if self.cleaned_data['file']:
            file = self.cleaned_data['file']
            contract.file_name = file.name
            contract.file_size = file.size

            # Get MIME type
            file_chunk = file.read(1024)
            file.seek(0)
            mime = magic.Magic(mime=True)
            detected_type = mime.from_buffer(file_chunk)

            # If we get a generic type, determine MIME type from extension
            ext = os.path.splitext(file.name)[1].lower()
            if detected_type == 'application/octet-stream':
                mime_map = {
                    '.pdf': 'application/pdf',
                    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                    '.txt': 'text/plain'
                }
                contract.mime_type = mime_map.get(ext, detected_type)
            else:
                contract.mime_type = detected_type

        if commit:
            contract.save()

        return contract


class QuestionTemplateForm(forms.ModelForm):
    """Form for creating/editing question templates."""

    class Meta:
        model = QuestionTemplate
        fields = ['question_text', 'order', 'is_active']
        widgets = {
            'question_text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Enter your question...'
            }),
            'order': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 0
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Set default order to be last
        if not self.instance.pk:
            max_order = QuestionTemplate.objects.aggregate(
                max_order=forms.models.Max('order')
            )['max_order']
            self.fields['order'].initial = (max_order or 0) + 1


class QueryForm(forms.Form):
    """Form for querying a contract."""
    question = forms.CharField(
        max_length=1000,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'Ask a question about this contract...'
        })
    )

    def clean_question(self):
        """Clean and validate the question."""
        question = self.cleaned_data.get('question', '').strip()

        if not question:
            raise ValidationError('Please enter a question.')

        if len(question) < 5:
            raise ValidationError('Question is too short. Please be more specific.')

        return question