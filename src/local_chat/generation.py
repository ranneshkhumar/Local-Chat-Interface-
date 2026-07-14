from pydantic import BaseModel, Field


class GenerationSettings(BaseModel):
    """Parameters controlling the model's text generation (sampling) behaviors.
    
    This encapsulates settings like temperature, top_p, top_k, etc.,
    and utilizes Pydantic validation when modifications are attempted.
    """

    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="Response creativity (0.0 to 2.0)")
    top_p: float = Field(default=0.9, ge=0.0, le=1.0, description="Nucleus sampling probability (0.0 to 1.0)")
    top_k: int = Field(default=40, ge=0, description="Top-K token selection limit (>= 0)")
    repeat_penalty: float = Field(default=1.1, ge=0.0, description="Repetition prevention penalty (>= 0.0)")
    seed: int = Field(default=0, description="Random seed (0 to disable)")
    num_predict: int = Field(default=128, ge=-2, description="Maximum tokens to generate (-1 for infinite, -2 for default)")

    model_config = {
        "validate_assignment": True
    }
