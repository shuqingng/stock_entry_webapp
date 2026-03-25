from pydantic import BaseModel


class Settings(BaseModel):
    default_period: str = "1y"
    short_period: int = 20
    long_period: int = 50


settings = Settings()
