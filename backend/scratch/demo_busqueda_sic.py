import sys
import os
# Agregar la carpeta 'backend' al path para poder importar 'app'
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import chromadb
from app.modules.conocimiento.normativa.vector_store import CollectionManager
from app.modules.conocimiento.normativa.batch_loader import BatchLoader
from app.modules.conocimiento.normativa.smart_retriever import SmartRetriever

print("1. Levantando base de datos temporal en memoria...")
cliente_temporal = chromadb.EphemeralClient()
gestor_colecciones = CollectionManager(chroma_client=cliente_temporal)

print("2. Cargando y procesando la ley de la SIC (Estatuto del Consumidor, etc.)...")
cargador = BatchLoader(collection_manager=gestor_colecciones)
cargador.load_full_marco_pipeline() # Carga y genera embeddings

print("\n=======================================================")
pqr_text = "Compré un televisor hace 2 meses, se dañó la pantalla de la nada, y la tienda no me quiere valer la garantía ni devolverme el dinero. Exijo una solución."
print(f"📩 PQR DEL CLIENTE: '{pqr_text}'")
print("=======================================================\n")

print("3. El Bibliotecario Inteligente está filtrando y buscando...\n")
buscador = SmartRetriever(collection_manager=gestor_colecciones)

# Simulamos que el sistema ya clasificó la queja como "Reclamo" para "Protección al Consumidor (SIC-PC)"
resultados = buscador.retrieve_from_marco(
    query_text=pqr_text,
    id_marco_normativo="sic-marco-normativo-colombia-v1",
    department_code="SIC-PC", 
    ticket_type="reclamo"
)

print(f"✅ ¡Éxito! El sistema extrajo {len(resultados)} fragmentos exactos de la ley para responder:\n")

for i, res in enumerate(resultados, 1):
    print(f"🔹 FRAGMENTO {i} (Extraído de: {res['metadata']['document_source']})")
    print(f"   Relevancia (Score): {res['score']:.4f}")
    print(f"   Texto de la Ley:")
    print(f"   {res['text']}\n")
    print("-" * 50)
