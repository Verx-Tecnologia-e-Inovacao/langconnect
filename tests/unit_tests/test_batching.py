"""
Testes para verificar o processamento em lotes no método upsert.
Este teste simula a criação de um grande número de documentos e verifica
se o processamento em lotes está funcionando corretamente.
"""
import asyncio
import logging
from typing import List
from unittest.mock import patch

import pytest
from langchain_core.documents import Document

from langconnect.database.collections import Collection

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@pytest.mark.asyncio
async def test_document_batching():
    """Testar o processamento em lotes no método upsert."""
    # Criar uma coleção de teste
    collection = Collection(collection_id="test_collection", user_id="test_user")
    
    # Criar um grande número de documentos para simular um upload grande
    # que excederia o limite de tokens
    num_docs = 500  # Número suficiente para garantir múltiplos lotes
    
    logger.info(f"Criando {num_docs} documentos para teste...")
    
    # Criar documentos com conteúdo suficiente para simular um grande upload
    documents: List[Document] = []
    for i in range(num_docs):
        # Cada documento tem um conteúdo de tamanho razoável
        content = f"Documento de teste {i} " * 50  # Repetir para aumentar o tamanho
        doc = Document(
            page_content=content,
            metadata={
                "source": f"test_source_{i}",
                "file_id": f"test_file_{i // 10}",  # Agrupar documentos por file_id
            }
        )
        documents.append(doc)
    
    logger.info(f"Documentos criados. Iniciando upsert com processamento em lotes...")
    
    # Mock para o método _get_details_or_raise
    async def mock_get_details():
        return {"table_id": "test_table"}
    
    # Substituir o método _get_details_or_raise
    collection._get_details_or_raise = mock_get_details
    
    # Lista para armazenar os lotes processados
    batches = []
    
    # Mock da classe vectorstore
    class MockVectorStore:
        def add_documents(self, docs):
            batch_size = len(docs)
            batches.append(batch_size)
            logger.info(f"Adicionando lote com {batch_size} documentos")
            return [f"doc_id_{i}" for i in range(len(docs))]
    
    # Criar uma instância do mock
    mock_store = MockVectorStore()
    
    # Usar patch para substituir a função get_vectorstore no módulo onde é usada
    with patch('langconnect.database.collections.get_vectorstore', return_value=mock_store):
        # Executar o método upsert
        added_ids = await collection.upsert(documents)
        
        # Verificar se os documentos foram processados em lotes
        logger.info(f"Número de lotes processados: {len(batches)}")
        logger.info(f"Tamanho dos lotes: {batches}")
        
        # Verificar se o número total de documentos está correto
        total_docs = sum(batches)
        logger.info(f"Total de documentos processados: {total_docs}")
        
        # Usar assert do pytest
        assert total_docs == num_docs, f"Esperado {num_docs} documentos, mas {total_docs} foram processados"
        
        # Verificar se os documentos foram divididos em múltiplos lotes
        assert len(batches) > 1, "Os documentos não foram processados em múltiplos lotes"
        
        logger.info("Teste concluído com sucesso!")
