import requests
import json
import logging
from typing import Optional, List, Dict, Any
from app.config import settings

logger = logging.getLogger(__name__)

class SupabaseDB:
    def __init__(self):
        self.url = settings.SUPABASE_URL.rstrip('/')
        self.anon_key = settings.SUPABASE_ANON_KEY
        self.headers = {
            "apikey": self.anon_key,
            "Authorization": f"Bearer {self.anon_key}",
            "Content-Type": "application/json",
            "Prefer": "return=representation"
        }

    def table(self, table_name: str):
        return SupabaseTable(self.url, table_name, self.headers)

class SupabaseTable:
    def __init__(self, base_url: str, table_name: str, headers: dict):
        self.endpoint = f"{base_url}/rest/v1/{table_name}"
        self.headers = headers

    def select(self, query: str = "*", params: Optional[dict] = None) -> List[Dict[str, Any]]:
        try:
            p = {"select": query}
            if params:
                p.update(params)
            res = requests.get(self.endpoint, headers=self.headers, params=p, timeout=8)
            if res.ok:
                return res.json()
            logger.warning(f"Supabase select {self.endpoint} failed: {res.status_code} - {res.text}")
            return []
        except Exception as e:
            logger.error(f"Supabase select error: {e}")
            return []

    def insert(self, data: Dict[str, Any] or List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        try:
            payload = data if isinstance(data, list) else [data]
            res = requests.post(self.endpoint, headers=self.headers, json=payload, timeout=8)
            if res.ok:
                return res.json()
            logger.warning(f"Supabase insert {self.endpoint} failed: {res.status_code} - {res.text}")
            return []
        except Exception as e:
            logger.error(f"Supabase insert error: {e}")
            return []

    def update(self, filter_param: str, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        try:
            url = f"{self.endpoint}?{filter_param}"
            res = requests.patch(url, headers=self.headers, json=data, timeout=8)
            if res.ok:
                return res.json()
            logger.warning(f"Supabase update {url} failed: {res.status_code} - {res.text}")
            return []
        except Exception as e:
            logger.error(f"Supabase update error: {e}")
            return []

    def delete(self, filter_param: str) -> bool:
        try:
            url = f"{self.endpoint}?{filter_param}"
            res = requests.delete(url, headers=self.headers, timeout=8)
            return res.ok
        except Exception as e:
            logger.error(f"Supabase delete error: {e}")
            return False

# Global Singleton
supabase_db = SupabaseDB()

def get_supabase():
    return supabase_db
