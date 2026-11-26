"""
Serveur MCP qui publie l'outil distant `rag_multimodal` (Streamable HTTP).

    python mcp_rag_server.py        -> http://localhost:23001/mcp
"""
import os

from mcp.server.fastmcp import FastMCP

from rag_multimodal import arepondre, vs

mcp = FastMCP(name="sav-rag-multimodal", host="0.0.0.0", port=int(os.getenv("MCP_RAG_PORT", 23001)))


@mcp.tool()
async def rag_multimodal(question: str, image_ref: str = "") -> str:
    """Assistance documentaire SAV : recherche des passages et des figures dans les manuels des appareils
    (imprimante PX-200, téléviseur TV-55) et produit une réponse sourcée.

    Args:
        question: question du client (symptôme, voyant, pictogramme, procédure...)
        image_ref: référence de la photo de l'écran jointe par le client (ex: img_px200_01), vide si aucune
    """
    print(f"[MCP] rag_multimodal(question={question!r}, image_ref={image_ref!r})")
    return await arepondre(question, image_ref or None)


if __name__ == "__main__":
    vs()  # charge (ou construit) la base Chroma avant d'accepter des requêtes
    mcp.run(transport="streamable-http")
