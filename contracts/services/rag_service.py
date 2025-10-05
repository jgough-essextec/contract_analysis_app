"""
RAG (Retrieval-Augmented Generation) service for contract question answering.
"""
import logging
from typing import Dict, List, Any, Optional
import openai
from django.conf import settings

from .vector_service import VectorService
from ..models import Contract, QuestionTemplate

logger = logging.getLogger(__name__)


class RAGService:
    """Service for implementing RAG-based question answering on contracts."""

    def __init__(self):
        self.vector_service = VectorService()
        self.llm_model = "gpt-3.5-turbo"  # Can be configured
        openai.api_key = settings.OPENAI_API_KEY

    def query_contract(self, contract_id: int, question: str, top_k: int = 5) -> Dict[str, Any]:
        """
        Answer a question about a contract using RAG.

        Args:
            contract_id: ID of the contract to query
            question: Question to answer
            top_k: Number of relevant chunks to retrieve

        Returns:
            Dictionary containing:
            - answer: Generated answer
            - sources: Retrieved context chunks
            - confidence: Confidence score (if available)
        """
        try:
            # Retrieve relevant chunks
            relevant_chunks = self.vector_service.search_similar(
                query=question,
                contract_id=contract_id,
                top_k=top_k
            )

            if not relevant_chunks:
                return {
                    'answer': "I couldn't find relevant information in the contract to answer this question.",
                    'sources': [],
                    'confidence': 0.0
                }

            # Construct context from retrieved chunks
            context = self._build_context(relevant_chunks)

            # Generate answer using LLM
            answer = self.generate_answer(question, context)

            # Calculate confidence based on retrieval scores
            avg_score = sum(chunk['score'] for chunk in relevant_chunks) / len(relevant_chunks)
            confidence = min(avg_score, 1.0)  # Normalize to 0-1

            return {
                'answer': answer,
                'sources': relevant_chunks,
                'confidence': confidence
            }

        except Exception as e:
            logger.error(f"Error querying contract {contract_id}: {e}")
            return {
                'answer': f"An error occurred while processing your question: {str(e)}",
                'sources': [],
                'confidence': 0.0
            }

    def generate_answer(self, question: str, context: str) -> str:
        """
        Generate answer using LLM with retrieved context.

        Args:
            question: The question to answer
            context: Retrieved context from the contract

        Returns:
            Generated answer text
        """
        try:
            # Construct prompt
            system_prompt = """You are a legal contract analysis assistant. Your role is to answer questions about contracts based solely on the provided context.

Important guidelines:
1. Only use information from the provided context
2. If the context doesn't contain enough information to answer the question, say so clearly
3. Be precise and cite specific sections when possible
4. Use clear, professional language
5. If there are ambiguities, mention them"""

            user_prompt = f"""Context from the contract:
{context}

Question: {question}

Please provide a clear and accurate answer based solely on the contract context above."""

            # Call OpenAI API
            response = openai.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,  # Low temperature for more consistent answers
                max_tokens=500
            )

            return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"Error generating answer: {e}")
            raise

    def answer_template_question(self, contract_id: int, question_template: QuestionTemplate) -> Dict[str, Any]:
        """
        Answer a specific template question for a contract.

        Args:
            contract_id: ID of the contract
            question_template: QuestionTemplate instance

        Returns:
            Answer dictionary with text, confidence, and sources
        """
        return self.query_contract(
            contract_id=contract_id,
            question=question_template.question_text,
            top_k=5
        )

    def batch_answer_questions(self, contract_id: int, question_templates: List[QuestionTemplate]) -> List[Dict[str, Any]]:
        """
        Answer multiple template questions for a contract.

        Args:
            contract_id: ID of the contract
            question_templates: List of QuestionTemplate instances

        Returns:
            List of answer dictionaries
        """
        results = []

        for template in question_templates:
            try:
                result = self.answer_template_question(contract_id, template)
                result['question_id'] = template.id
                results.append(result)
            except Exception as e:
                logger.error(f"Error answering question {template.id}: {e}")
                results.append({
                    'question_id': template.id,
                    'answer': f"Error processing question: {str(e)}",
                    'sources': [],
                    'confidence': 0.0
                })

        return results

    def _build_context(self, chunks: List[Dict[str, Any]], max_context_length: int = 3000) -> str:
        """
        Build context string from retrieved chunks.

        Args:
            chunks: List of retrieved chunks sorted by relevance
            max_context_length: Maximum length of context in characters

        Returns:
            Formatted context string
        """
        context_parts = []
        current_length = 0

        for i, chunk in enumerate(chunks):
            chunk_text = chunk['text']
            chunk_intro = f"\n[Section {i+1} - Relevance: {chunk['score']:.2f}]\n"

            # Check if adding this chunk would exceed the limit
            if current_length + len(chunk_intro) + len(chunk_text) > max_context_length:
                break

            context_parts.append(chunk_intro)
            context_parts.append(chunk_text)
            context_parts.append("\n")

            current_length += len(chunk_intro) + len(chunk_text) + 1

        return ''.join(context_parts)

    def validate_answer(self, answer: str, sources: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Validate and score the generated answer.

        Args:
            answer: Generated answer text
            sources: Source chunks used

        Returns:
            Validation results including confidence adjustments
        """
        validation = {
            'is_valid': True,
            'warnings': [],
            'confidence_adjustment': 0.0
        }

        # Check if answer admits uncertainty
        uncertainty_phrases = [
            "doesn't contain",
            "couldn't find",
            "no information",
            "not mentioned",
            "unclear"
        ]

        if any(phrase in answer.lower() for phrase in uncertainty_phrases):
            validation['confidence_adjustment'] = -0.3
            validation['warnings'].append("Answer indicates uncertainty")

        # Check answer length
        if len(answer) < 20:
            validation['is_valid'] = False
            validation['warnings'].append("Answer too short")

        # Check if sources are highly relevant
        if sources and all(chunk['score'] < 0.5 for chunk in sources):
            validation['confidence_adjustment'] = -0.2
            validation['warnings'].append("Low relevance scores for all sources")

        return validation