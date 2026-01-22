import os


class Settings:
    def __init__(self) -> None:
        self.ZOHO_CLIENT_ID = os.getenv("ZOHO_CLIENT_ID", "")
        self.ZOHO_CLIENT_SECRET = os.getenv("ZOHO_CLIENT_SECRET", "")
        self.ZOHO_REFRESH_TOKEN = os.getenv("ZOHO_REFRESH_TOKEN", "")
        self.ZOHO_ORG_ID = os.getenv("ZOHO_ORG_ID", "")

        self.ZOHO_BASE_URL = os.getenv("ZOHO_API_BASE") or os.getenv("ZOHO_BOOKS_API_BASE") or os.getenv("ZOHO_BASE_URL") or ""

        self.ZOHO_TAX_ID_EXEMPT = os.getenv("ZOHO_TAX_ID_EXEMPT", "")
        self.ZOHO_TAX_ID_GST_5 = os.getenv("ZOHO_TAX_ID_GST_5", "")
        self.ZOHO_TAX_ID_GST_12 = os.getenv("ZOHO_TAX_ID_GST_12", "")
        self.ZOHO_TAX_ID_GST_18 = os.getenv("ZOHO_TAX_ID_GST_18", "")

    def get_tax_id_override(self, vehicle_type: str):
        return os.getenv(f"ZOHO_TAX_ID_{vehicle_type.upper()}")


settings = Settings()
