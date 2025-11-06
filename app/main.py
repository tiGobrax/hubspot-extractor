from fastapi import FastAPI, HTTPException
from app.utils.logger import logger
from app.extract.hubspot_client import HubSpotClient

app = FastAPI(title="HubSpot Extractor")

@app.get("/health")
def health_check():
    logger.info("Healthcheck OK")
    return {"status": "ok"}


@app.get("/extract/full/{object_type}")
async def full_extract(object_type: str):
    """Executa extração completa do objeto informado."""
    try:
        client = HubSpotClient()
        output_path = await client.fetch_all(object_type)
        if not output_path:
            raise HTTPException(status_code=404, detail="Nenhum dado retornado.")
        return {"status": "success", "mode": "full", "path": str(output_path)}
    except Exception as e:
        logger.error(f"Erro na extração full: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/extract/incremental/{object_type}")
async def incremental_extract(object_type: str):
    """Executa extração incremental do objeto informado."""
    try:
        client = HubSpotClient()
        output_path = await client.fetch_incremental(object_type)
        if not output_path:
            return {
                "status": "success",
                "mode": "incremental",
                "message": "Nenhum novo registro encontrado."
            }
        return {"status": "success", "mode": "incremental", "path": str(output_path)}
    except Exception as e:
        logger.error(f"Erro na extração incremental: {e}")
        raise HTTPException(status_code=500, detail=str(e))
