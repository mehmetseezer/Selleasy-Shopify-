# web_utils.py (veya ana dosyan hangisiyse)

import requests
from typing import Optional, Union, Dict, Any
from bs4 import BeautifulSoup
from utils.logger import logger  # Buradan logger'ı alıyoruz

DEFAULT_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Accept-Language': 'en-US,en;q=0.9',
}
DEFAULT_TIMEOUT = 10

def make_request(
    url: str,
    method: str = 'GET',
    params: Optional[Dict[str, Any]] = None,
    data: Optional[Union[Dict[str, Any], str, bytes]] = None,
    json: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
    timeout: Optional[int] = None,
) -> requests.Response:
    final_headers = {**DEFAULT_HEADERS, **(headers or {})}

    try:
        response = requests.request(
            method=method.upper(),
            url=url,
            params=params,
            data=data,
            json=json,
            headers=final_headers,
            timeout=timeout or DEFAULT_TIMEOUT
        )
        response.raise_for_status()
        return response
    except requests.exceptions.RequestException as e:
        logger.error(f"[make_request] Request failed: {e}")
        raise RuntimeError(f"Request failed: {str(e)}")

def get_html(url: str, params: Optional[dict] = None, headers: Optional[dict] = None) -> str:
    try:
        return make_request(url, 'GET', params=params, headers=headers).text
    except RuntimeError as e:
        logger.error(f"[get_html] HTML alınamadı: {e}")
        raise

def get_json(url: str, params: Optional[dict] = None, headers: Optional[dict] = None) -> dict:
    try:
        response = make_request(url, 'GET', params=params, headers=headers)
        
        content_type = response.headers.get('Content-Type', '')
        if 'application/json' not in content_type.lower():
            raise RuntimeError(f"Beklenen JSON, ancak gelen veri tipi: {content_type}")
        return response.json()
    
    except RuntimeError as e:
        raise
    except ValueError as e:
        raise RuntimeError(f"JSON parse failed: {str(e)}")

def get_soup(url: str, parser: str = 'html.parser', **kwargs) -> BeautifulSoup:
    try:
        html = get_html(url, **kwargs)
    except RuntimeError as e:
        logger.error(f"[get_soup] HTML alınırken hata oluştu: {e}")
        raise RuntimeError(f"[get_soup] HTML alınırken hata oluştu: {str(e)}")

    try:
        return BeautifulSoup(html, parser)
    except Exception as e:
        logger.error(f"[get_soup] HTML parse edilirken hata oluştu: {e}")
        raise RuntimeError(f"[get_soup] HTML parse edilirken hata oluştu: {str(e)}")
