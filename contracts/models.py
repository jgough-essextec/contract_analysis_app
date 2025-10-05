from django.db import models


class Contract(models.Model):
    """Model for storing contract documents and their metadata."""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed')
    ]

    title = models.CharField(max_length=500)
    file = models.FileField(upload_to='contracts/%Y/%m/%d/')
    file_name = models.CharField(max_length=255)
    file_size = models.BigIntegerField()
    mime_type = models.CharField(max_length=100)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    parsed_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending'
    )
    raw_text = models.TextField(blank=True)
    formatted_content = models.JSONField(default=dict)  # Store structure
    milvus_collection_id = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ['-uploaded_at']

    def __str__(self):
        return self.title


class QuestionTemplate(models.Model):
    """Model for storing predefined question templates."""
    question_text = models.TextField()
    order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.question_text[:100]


class ContractAnswer(models.Model):
    """Model for storing answers to questions about contracts."""
    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name='answers')
    question_template = models.ForeignKey(QuestionTemplate, on_delete=models.CASCADE)
    answer_text = models.TextField()
    confidence_score = models.FloatField(null=True, blank=True)
    answered_at = models.DateTimeField(auto_now=True)
    source_chunks = models.JSONField(default=list)  # References to relevant text chunks

    class Meta:
        unique_together = ['contract', 'question_template']

    def __str__(self):
        return f"{self.contract.title} - {self.question_template.question_text[:50]}"


class QueryHistory(models.Model):
    """Model for storing user query history on contracts."""
    contract = models.ForeignKey(Contract, on_delete=models.CASCADE, related_name='queries')
    question = models.TextField()
    answer = models.TextField()
    context_used = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.contract.title} - {self.question[:50]}"
