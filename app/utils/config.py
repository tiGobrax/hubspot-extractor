import os
from dotenv import load_dotenv
from app.utils.logger import logger

def load_config():
    """
    Carrega o HUBSPOT_TOKEN:
    1. Primeiro tenta ler do .env local.
    2. Se não encontrar, usa variáveis de ambiente (ex: GitHub Secrets, CI/CD).
    """
    env_path = os.path.join(os.getcwd(), ".env")

    if os.path.exists(env_path):
        load_dotenv(env_path)
        logger.info("✅ Variáveis carregadas do arquivo .env")
    else:
        logger.info("🔐 Nenhum .env encontrado — usando variáveis de ambiente do sistema (GitHub Secrets, CI/CD, etc).")

    hubspot_token = os.getenv("HUBSPOT_TOKEN")

    if not hubspot_token:
        logger.warning("⚠️ HUBSPOT_TOKEN não definido. A API do HubSpot retornará 401 Unauthorized.")

    return {"HUBSPOT_TOKEN": hubspot_token}
