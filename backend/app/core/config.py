from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración de la aplicación cargada desde variables de entorno."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Soporte TI"
    database_url: str = "postgresql+asyncpg://soporte:soporte_dev_password_cambiame@localhost:5432/soporte_ti"
    secret_key: str = "cambiame-por-una-clave-secreta-larga-y-aleatoria-de-32-chars"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480
    cookie_name: str = "access_token"
    cookie_secure: bool = False

    initial_admin_email: str = "admin@empresa.local"
    initial_admin_password: str = "Admin1234!"
    initial_admin_name: str = "Administrador Sistemas"


settings = Settings()
