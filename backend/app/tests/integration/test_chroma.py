import pytest
from app.db.chroma import get_chroma_client
from app.modules.rag.embeddings import obtener_embedding_model

def test_chroma_integration():
    try:
        cliente = get_chroma_client()
        cliente.heartbeat()
    except Exception as exc:
        pytest.skip(f"Chroma server no disponible: {exc}")

    coleccion = cliente.get_or_create_collection(name="base_conocimiento")

    modelo_embedding = obtener_embedding_model()

    documentos = [
        ("doc_relevante", "Toda peticion debe resolverse dentro de los quince dias siguientes a su recepcion."),
        ("doc_irrelevante", "Toda accion tiene una reaccion igual y contraria."),
    ]

    for id_doc, texto in documentos:
        vector = modelo_embedding.get_text_embedding(texto)
        coleccion.add(
            ids=[id_doc],
            embeddings=[vector],
            documents=[texto],
            metadatas=[{
                "id_organizacion": "org_prueba",
                "tipo_documento": "NORMATIVA_INTERNA",
                "department_code": "N/A",
                "ticket_type": "PETITION",
                "document_source": "prueba_manual",
            }],
        )

    pregunta = "¿Cuantos dias tiene una entidad para responder una peticion?"
    vector_pregunta = modelo_embedding.get_text_embedding(pregunta)

    resultado = coleccion.query(
        query_embeddings=[vector_pregunta],
        n_results=1,
    )

    assert len(resultado["documents"][0]) > 0

if __name__ == "__main__":
    test_chroma_integration()
