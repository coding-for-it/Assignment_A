import numpy as np
from fastembed import TextEmbedding

# Loads the model (downloads it the first time)
model = TextEmbedding("BAAI/bge-small-en-v1.5")


def embed(text: str) -> np.ndarray:
    """Turn text into a list of numbers (a vector)."""
    return np.array(next(iter(model.embed([text]))))


def embed_list(text: str) -> list[float]:
    """Same as embed(), but as a plain list that MySQL can store as JSON."""
    return embed(text).tolist()


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    """How similar two vectors are: closer to 1 = more similar meaning."""
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))


if __name__ == "__main__":
    post = (
        "Diwali Food Delivery Discount. Swiggy offering flat 5% off on all "
        "delivery orders above 300 rupees during Diwali week."
    )
    interests = {
        "PhonePe": "Food delivery offers, festive discounts and cashback partnerships",
        "HDFC Bank": "Credit card offers, EMI deals, shopping and dining rewards, and merchant payment partnerships",
        "Bajaj Auto": "Motorcycle financing, dealership networks, vehicle exports and auto industry news",
    }

    post_vec = embed(post)
    for name, text in interests.items():
        print(f"{name:12} {cosine(post_vec, embed(text)):.3f}")