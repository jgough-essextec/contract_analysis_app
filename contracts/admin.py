from django.contrib import admin
from .models import Contract, QuestionTemplate, ContractAnswer, QueryHistory


@admin.register(Contract)
class ContractAdmin(admin.ModelAdmin):
    """Admin interface for Contract model."""
    list_display = ['title', 'file_name', 'status', 'uploaded_at', 'parsed_at']
    list_filter = ['status', 'uploaded_at', 'parsed_at']
    search_fields = ['title', 'file_name', 'raw_text']
    readonly_fields = ['uploaded_at', 'parsed_at', 'file_size', 'mime_type']
    ordering = ['-uploaded_at']

    fieldsets = (
        ('Basic Information', {
            'fields': ('title', 'file', 'file_name', 'mime_type', 'file_size')
        }),
        ('Processing Status', {
            'fields': ('status', 'uploaded_at', 'parsed_at', 'milvus_collection_id')
        }),
        ('Content', {
            'fields': ('raw_text', 'formatted_content'),
            'classes': ('collapse',)
        }),
    )


@admin.register(QuestionTemplate)
class QuestionTemplateAdmin(admin.ModelAdmin):
    """Admin interface for QuestionTemplate model."""
    list_display = ['question_text', 'order', 'is_active', 'created_at']
    list_editable = ['order', 'is_active']
    list_filter = ['is_active', 'created_at']
    search_fields = ['question_text']
    ordering = ['order']


@admin.register(ContractAnswer)
class ContractAnswerAdmin(admin.ModelAdmin):
    """Admin interface for ContractAnswer model."""
    list_display = ['contract', 'question_template', 'confidence_score', 'answered_at']
    list_filter = ['answered_at', 'question_template', 'confidence_score']
    search_fields = ['contract__title', 'answer_text', 'question_template__question_text']
    readonly_fields = ['answered_at']
    ordering = ['-answered_at']

    fieldsets = (
        ('Question & Contract', {
            'fields': ('contract', 'question_template')
        }),
        ('Answer Details', {
            'fields': ('answer_text', 'confidence_score', 'answered_at')
        }),
        ('Source Information', {
            'fields': ('source_chunks',),
            'classes': ('collapse',)
        }),
    )


@admin.register(QueryHistory)
class QueryHistoryAdmin(admin.ModelAdmin):
    """Admin interface for QueryHistory model."""
    list_display = ['contract', 'question_preview', 'created_at']
    list_filter = ['created_at', 'contract']
    search_fields = ['contract__title', 'question', 'answer']
    readonly_fields = ['created_at']
    ordering = ['-created_at']

    def question_preview(self, obj):
        """Show first 50 characters of the question."""
        return obj.question[:50] + '...' if len(obj.question) > 50 else obj.question
    question_preview.short_description = 'Question'

    fieldsets = (
        ('Query Information', {
            'fields': ('contract', 'question', 'answer', 'created_at')
        }),
        ('Context', {
            'fields': ('context_used',),
            'classes': ('collapse',)
        }),
    )
