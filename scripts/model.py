"""python -m scripts.model [--mirror]。仅使用 safetensors。"""
import argparse
from hashlib import sha256
from backend.config import MODEL_DIR, MODEL_ID, MODEL_OFFLINE
from backend.db.connection import vector_param

REV = "7999e1d3359715c523056ef9478215996d62a620"
DIGEST = "354763b9b1357bc9c44f62c6be2276321081ed2567773608c0d0785b61d5a026"


def check_model(mirror: bool = False) -> None:
    from sentence_transformers import SentenceTransformer
    from huggingface_hub import snapshot_download

    weight = MODEL_DIR / "model.safetensors"
    required = ["config.json", "modules.json", "1_Pooling/config.json", "tokenizer.json",
                "tokenizer_config.json", "vocab.txt", "special_tokens_map.json",
                "sentence_bert_config.json", "config_sentence_transformers.json"]
    if not weight.exists() or any(not (MODEL_DIR / n).exists() for n in required):
        if MODEL_OFFLINE:
            raise RuntimeError("离线文件不完整，请复制完整快照到 MODEL_DIR")
        print("正在下载模型到", MODEL_DIR)
        patterns = ["*.json", "*.txt", "README.md"]
        if not mirror:
            patterns.append("model.safetensors")
        snapshot_download(MODEL_ID, revision=REV, local_dir=MODEL_DIR, allow_patterns=patterns)
        if mirror and not weight.exists():
            import requests
            response = requests.get(f"https://modelscope.cn/models/{MODEL_ID}/resolve/master/model.safetensors",
                                    timeout=120)
            response.raise_for_status()
            if sha256(response.content).hexdigest() != DIGEST:
                raise RuntimeError("镜像权重不匹配，已停止")
            with weight.open("xb") as out:
                out.write(response.content)
    if sha256(weight.read_bytes()).hexdigest() != DIGEST:
        raise RuntimeError("权重校验失败，保留原文件，请改用新目录重新下载")
    model = SentenceTransformer(str(MODEL_DIR), device="cpu", local_files_only=True)
    vector_param(model.encode("数据库事务", normalize_embeddings=True).tolist())
    print("本地 CPU 编码成功，维数 512")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mirror", action="store_true", help="仅权重改从 ModelScope 下载")
    check_model(parser.parse_args().mirror)
