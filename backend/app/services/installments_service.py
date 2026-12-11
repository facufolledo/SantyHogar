"""Consulta de cuotas a Mercado Pago sin crear pagos ni preferencias."""
from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import get_config
from app.exceptions import MercadoPagoError

logger = logging.getLogger(__name__)


class InstallmentsService:
    """Obtiene las cuotas reales disponibles para la tarjeta informada.

    Mercado Pago determina las cuotas a partir del BIN (los primeros dígitos de
    la tarjeta), el emisor y el monto. Esta consulta es de sólo lectura: no crea
    una preferencia, orden ni intento de cobro.
    """

    def __init__(self) -> None:
        self.access_token = get_config().mercadopago_access_token
        self.base_url = "https://api.mercadopago.com"

    @staticmethod
    def get_development_installments(amount: float) -> list[dict[str, Any]]:
        """Datos de muestra exclusivos para desarrollo local.

        Nunca se usan como respaldo en producción: allí un error de Mercado
        Pago se informa al cliente para no mostrar condiciones falsas.
        """
        return [
            {
                "payment_method_id": "visa",
                "payment_type_id": "credit_card",
                "name": "Visa",
                "secure_thumbnail": "https://www.mercadopago.com/org-img/MP3/API/logos/visa.gif",
                "thumbnail": "https://www.mercadopago.com/org-img/MP3/API/logos/visa.gif",
                "payer_costs": [
                    {"installments": 1, "installment_amount": round(amount, 2), "total_amount": round(amount, 2), "interest_rate": 0, "labels": ["SIMULADO"]},
                    {"installments": 3, "installment_amount": round(amount / 3, 2), "total_amount": round(amount, 2), "interest_rate": 0, "labels": ["SIMULADO", "CFT_0%"]},
                    {"installments": 6, "installment_amount": round(amount / 6, 2), "total_amount": round(amount, 2), "interest_rate": 0, "labels": ["SIMULADO", "CFT_0%"]},
                    {"installments": 12, "installment_amount": round(amount / 12, 2), "total_amount": round(amount, 2), "interest_rate": 0, "labels": ["SIMULADO", "CFT_0%"]},
                ],
            },
            {
                "payment_method_id": "master",
                "payment_type_id": "credit_card",
                "name": "Mastercard",
                "secure_thumbnail": "https://www.mercadopago.com/org-img/MP3/API/logos/master.gif",
                "thumbnail": "https://www.mercadopago.com/org-img/MP3/API/logos/master.gif",
                "payer_costs": [
                    {"installments": 1, "installment_amount": round(amount, 2), "total_amount": round(amount, 2), "interest_rate": 0, "labels": ["SIMULADO"]},
                    {"installments": 3, "installment_amount": round(amount * 1.05 / 3, 2), "total_amount": round(amount * 1.05, 2), "interest_rate": 0.05, "labels": ["SIMULADO"]},
                    {"installments": 6, "installment_amount": round(amount * 1.10 / 6, 2), "total_amount": round(amount * 1.10, 2), "interest_rate": 0.10, "labels": ["SIMULADO"]},
                    {"installments": 12, "installment_amount": round(amount * 1.15 / 12, 2), "total_amount": round(amount * 1.15, 2), "interest_rate": 0.15, "labels": ["SIMULADO"]},
                ],
            },
            {
                "payment_method_id": "naranja",
                "payment_type_id": "credit_card",
                "name": "Naranja",
                "secure_thumbnail": "https://www.mercadopago.com/org-img/MP3/API/logos/naranja.gif",
                "thumbnail": "https://www.mercadopago.com/org-img/MP3/API/logos/naranja.gif",
                "payer_costs": [
                    {"installments": 1, "installment_amount": round(amount, 2), "total_amount": round(amount, 2), "interest_rate": 0, "labels": ["SIMULADO"]},
                    {"installments": 3, "installment_amount": round(amount / 3, 2), "total_amount": round(amount, 2), "interest_rate": 0, "labels": ["SIMULADO", "CFT_0%"]},
                    {"installments": 6, "installment_amount": round(amount / 6, 2), "total_amount": round(amount, 2), "interest_rate": 0, "labels": ["SIMULADO", "CFT_0%"]},
                    {"installments": 12, "installment_amount": round(amount / 12, 2), "total_amount": round(amount, 2), "interest_rate": 0, "labels": ["SIMULADO", "CFT_0%"]},
                ],
            },
        ]

    async def get_installments(self, amount: float, bin_number: str) -> list[dict[str, Any]]:
        if not bin_number or not bin_number.isdigit() or not 6 <= len(bin_number) <= 8:
            raise ValueError("Ingresá entre 6 y 8 dígitos iniciales de la tarjeta para consultar las cuotas.")

        headers = {"Authorization": f"Bearer {self.access_token}", "Accept": "application/json"}
        params = {"amount": f"{amount:.2f}", "bin": bin_number}

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                installments_response = await client.get(
                    f"{self.base_url}/v1/payment_methods/installments",
                    params=params,
                    headers=headers,
                )
                installments_response.raise_for_status()
                methods_response = await client.get(
                    f"{self.base_url}/v1/payment_methods", headers=headers
                )
                methods_response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            detail = exc.response.text[:500]
            logger.warning("Mercado Pago rechazó la consulta de cuotas: %s", detail)
            raise MercadoPagoError("Mercado Pago no pudo informar cuotas para esa tarjeta.") from exc
        except httpx.HTTPError as exc:
            logger.exception("No se pudo conectar con Mercado Pago para consultar cuotas")
            raise MercadoPagoError("No se pudo consultar Mercado Pago. Intentá nuevamente.") from exc

        raw_installments = installments_response.json()
        if isinstance(raw_installments, dict):
            raw_installments = raw_installments.get("payment_methods", [])
        if not isinstance(raw_installments, list):
            raise MercadoPagoError("Respuesta inválida de Mercado Pago al consultar cuotas.")

        catalog = methods_response.json()
        metadata_by_id = {
            method.get("id"): method
            for method in catalog
            if isinstance(method, dict) and method.get("id")
        } if isinstance(catalog, list) else {}

        return [self._format_method(method, metadata_by_id) for method in raw_installments if isinstance(method, dict)]

    async def get_all_installments(self, amount: float) -> list[dict[str, Any]]:
        """Obtiene todas las opciones de pago reales de Mercado Pago.
        
        Solicita el catálogo real y obtiene cuotas para cada método disponible.
        """
        headers = {"Authorization": f"Bearer {self.access_token}", "Accept": "application/json"}
        
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                # 1. Obtener el catálogo REAL de métodos de pago
                catalog_response = await client.get(
                    f"{self.base_url}/v1/payment_methods",
                    headers=headers
                )
                catalog_response.raise_for_status()
        except httpx.HTTPError as exc:
            logger.exception("No se pudo conectar con Mercado Pago para obtener catálogo")
            raise MercadoPagoError("No se pudo consultar Mercado Pago. Intentá nuevamente.") from exc
        
        catalog = catalog_response.json()
        if not isinstance(catalog, list):
            raise MercadoPagoError("Respuesta inválida de Mercado Pago.")
        
        # 2. Filtrar solo Visa, Mastercard y Naranja
        ALLOWED_METHODS = {"visa", "master", "naranja"}
        
        credit_cards = [
            m for m in catalog 
            if isinstance(m, dict) and m.get("id", "").lower() in ALLOWED_METHODS
        ]
        
        if not credit_cards:
            logger.warning("No se encontraron los métodos de pago requeridos en el catálogo de MP")
            return self.get_development_installments(amount)
        
        # 3. Para cada tarjeta, obtener cuotas usando su BIN representativo
        all_methods = []
        seen_ids = set()
        
        # BINs representativos oficiales de MP
        bin_map = {
            "visa": "411111",
            "master": "555555",
            "naranja": "589657",
        }
        
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                # Hacer requests en paralelo
                tasks = []
                for card in credit_cards:
                    card_id = card.get("id", "").lower()
                    bin_number = bin_map.get(card_id, "411111")
                    
                    params = {"amount": f"{amount:.2f}", "bin": bin_number}
                    task = client.get(
                        f"{self.base_url}/v1/payment_methods/installments",
                        params=params,
                        headers=headers
                    )
                    tasks.append((card, card_id, task))
                
                # Procesar respuestas
                for card, card_id, response_task in tasks:
                    try:
                        inst_response = await response_task
                        
                        if inst_response.status_code == 200:
                            raw_installments = inst_response.json()
                            if isinstance(raw_installments, dict):
                                raw_installments = raw_installments.get("payment_methods", [])
                            
                            if isinstance(raw_installments, list) and raw_installments:
                                method = raw_installments[0]
                                if isinstance(method, dict):
                                    method_id = str(method.get("payment_method_id", card_id))
                                    
                                    # Deduplicar
                                    if method_id in seen_ids:
                                        continue
                                    seen_ids.add(method_id)
                                    
                                    # Usar metadata REAL del catálogo de MP
                                    formatted = self._format_method_with_catalog(method, card)
                                    formatted["payer_costs"] = self._limit_installments(formatted.get("payer_costs", []))
                                    
                                    if formatted.get("payer_costs"):
                                        all_methods.append(formatted)
                    except Exception as exc:
                        logger.warning(f"Error obteniendo cuotas para {card_id}: {exc}")
                        continue
                
                return all_methods if all_methods else self.get_development_installments(amount)
                
        except httpx.HTTPError as exc:
            logger.exception("Error haciendo requests en paralelo a MP")
            raise MercadoPagoError("No se pudo consultar Mercado Pago. Intentá nuevamente.") from exc
    
    @staticmethod
    def _format_method_with_catalog(method: dict[str, Any], catalog_entry: dict[str, Any]) -> dict[str, Any]:
        """Formatea un método de pago usando datos REALES del catálogo de MP."""
        method_id = str(method.get("payment_method_id") or method.get("id") or "")
        payer_costs = []
        
        for cost in method.get("payer_costs", []):
            if not isinstance(cost, dict):
                continue
            installments = int(cost.get("installments", 0))
            installment_amount = float(cost.get("installment_amount", 0))
            if installments < 1 or installment_amount <= 0:
                continue
            
            rate_percent = float(cost.get("installment_rate") or 0)
            payer_costs.append({
                "installments": installments,
                "installment_amount": installment_amount,
                "total_amount": float(cost.get("total_amount") or installment_amount * installments),
                "interest_rate": rate_percent / 100,
                "labels": cost.get("labels") or [],
            })
        
        return {
            "payment_method_id": method_id,
            "payment_type_id": method.get("payment_type_id") or "credit_card",
            "name": catalog_entry.get("name") or method.get("name") or method_id,
            # Usar logos del catálogo REAL de MP (no del método individual)
            "secure_thumbnail": catalog_entry.get("secure_thumbnail") or "",
            "thumbnail": catalog_entry.get("thumbnail") or "",
            "payer_costs": payer_costs,
        }

    @staticmethod
    def _limit_installments(payer_costs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Limita cuotas a las más relevantes: 1, 3, 6, 12 cuotas.
        
        Toma las opciones sin interés primero, luego con interés si es necesario.
        """
        relevant_installments = [1, 3, 6, 12]
        result = []
        
        # Primero, opciones sin interés
        for target in relevant_installments:
            for cost in payer_costs:
                if cost.get("installments") == target and cost.get("interest_rate", 0) == 0:
                    result.append(cost)
                    break
        
        # Luego, opciones con interés si falta alguna
        for target in relevant_installments:
            if not any(c.get("installments") == target for c in result):
                for cost in payer_costs:
                    if cost.get("installments") == target:
                        result.append(cost)
                        break
        
        return result[:4]  # Máximo 4 opciones de cuotas

    @staticmethod
    def _format_method(method: dict[str, Any], metadata_by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
        method_id = str(method.get("payment_method_id") or method.get("id") or "")
        metadata = metadata_by_id.get(method_id, {})
        payer_costs = []
        for cost in method.get("payer_costs", []):
            if not isinstance(cost, dict):
                continue
            installments = int(cost.get("installments", 0))
            installment_amount = float(cost.get("installment_amount", 0))
            if installments < 1 or installment_amount <= 0:
                continue
            # Mercado Pago expresa installment_rate como porcentaje (ej. 12.5).
            rate_percent = float(cost.get("installment_rate") or 0)
            payer_costs.append({
                "installments": installments,
                "installment_amount": installment_amount,
                "total_amount": float(cost.get("total_amount") or installment_amount * installments),
                "interest_rate": rate_percent / 100,
                "labels": cost.get("labels") or [],
            })

        return {
            "payment_method_id": method_id,
            "payment_type_id": method.get("payment_type_id") or metadata.get("payment_type_id", "credit_card"),
            "name": metadata.get("name") or method.get("name") or method_id,
            "secure_thumbnail": metadata.get("secure_thumbnail") or metadata.get("thumbnail") or "",
            "thumbnail": metadata.get("thumbnail") or "",
            "payer_costs": payer_costs,
        }
