import httpx
import polars as pl
from datetime import datetime
from pathlib import Path
from app.utils.logger import logger
from app.utils.config import load_config
import time

# Carrega configuração unificada (.env local ou secret em ambiente)
config = load_config()
HUBSPOT_TOKEN = config["HUBSPOT_TOKEN"]
BASE_URL = "https://api.hubapi.com/crm/v3/objects"


class HubSpotClient:
    def __init__(self):
        if not HUBSPOT_TOKEN:
            raise ValueError("HUBSPOT_TOKEN não definido no ambiente (.env ou Secret)")
        self.headers = {
            "Authorization": f"Bearer {HUBSPOT_TOKEN}",
            "Content-Type": "application/json"
        }

    async def fetch_all(self, object_type: str) -> Path:
        """Extrai todos os registros de um objeto e salva em Parquet"""
        return await self._extract(object_type, incremental=False)

    async def fetch_incremental(self, object_type: str) -> Path:
        """Extrai apenas registros modificados após o último run"""
        return await self._extract(object_type, incremental=True)

    async def _extract(self, object_type: str, incremental: bool) -> Path:
        logger.info(f"Iniciando extração {'incremental' if incremental else 'completa'} do objeto: {object_type}")
        start_time = time.time()

        async with httpx.AsyncClient(timeout=60.0) as client:
            all_records = []
            after = None
            page = 1

            # carregar última data de execução
            metadata_dir = Path(f"metadata/{object_type}")
            metadata_dir.mkdir(parents=True, exist_ok=True)
            last_run_file = metadata_dir / "last_run.txt"
            last_run = None
            if incremental and last_run_file.exists():
                last_run = datetime.fromisoformat(last_run_file.read_text().strip())
                logger.info(f"Usando last_run: {last_run.isoformat()}")

            while True:
                params = {"limit": 100, "properties": "lastmodifieddate"}
                if after:
                    params["after"] = after

                logger.info(f"📦 Página {page} | solicitando {BASE_URL}/{object_type}")

                response = await client.get(
                    f"{BASE_URL}/{object_type}",
                    headers=self.headers,
                    params=params
                )

                if response.status_code != 200:
                    logger.error(f"❌ Erro {response.status_code}: {response.text[:200]}")
                    response.raise_for_status()

                data = response.json()
                records = data.get("results", [])

                # se for incremental, filtrar por data
                if incremental and last_run:
                    filtered = []
                    for r in records:
                        lm = r.get("properties", {}).get("lastmodifieddate")
                        if lm and datetime.fromisoformat(lm.replace("Z", "+00:00")) > last_run:
                            filtered.append(r)
                    records = filtered

                all_records.extend(records)
                logger.info(
                    f"✅ Página {page} processada — {len(records)} registros (total: {len(all_records)})"
                )

                after = data.get("paging", {}).get("next", {}).get("after")
                if not after:
                    break
                page += 1

        if not all_records:
            logger.warning(f"Nenhum registro retornado para {object_type}")
            return None

        df = pl.DataFrame(all_records)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_dir = Path(f"outputs/{object_type}/{timestamp}")
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / "data.parquet"
        df.write_parquet(output_path)

        # atualizar last_run
        last_modified_values = [
            r.get("properties", {}).get("lastmodifieddate")
            for r in all_records
            if r.get("properties", {}).get("lastmodifieddate")
        ]
        if last_modified_values:
            max_date = max(datetime.fromisoformat(d.replace("Z", "+00:00")) for d in last_modified_values)
            last_run_file.write_text(max_date.isoformat())
            logger.info(f"📅 last_run atualizado para {max_date.isoformat()}")

        elapsed = time.time() - start_time
        logger.info(
            f"🏁 Extração {'incremental' if incremental else 'completa'} concluída: "
            f"{len(df)} registros salvos em {output_path} ({elapsed:.2f}s)"
        )

        return output_path
