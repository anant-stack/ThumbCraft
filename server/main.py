import io, os
import cv2
import numpy as np
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, JSONResponse
import insightface
from insightface.app import FaceAnalysis

app = FastAPI(title="THUMBCRAFT Face Swap")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

analyser = FaceAnalysis(name="buffalo_l", providers=["CPUExecutionProvider"])
analyser.prepare(ctx_id=-1, det_size=(640, 640))
swapper = insightface.model_zoo.get_model("inswapper_128.onnx", download=True, download_zip=True)

def read_img(upload):
    data = np.frombuffer(upload.file.read(), np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR)

@app.get("/health")
def health():
    return {"status": "ok", "app": "thumbcraft-faceswap"}

@app.post("/swap")
async def swap(source: UploadFile = File(...), target: UploadFile = File(...)):
    src = read_img(source)
    tgt = read_img(target)
    if src is None or tgt is None:
        return JSONResponse({"error": "invalid image"}, status_code=400)
    src_faces = analyser.get(src)
    tgt_faces = analyser.get(tgt)
    if not src_faces:
        return JSONResponse({"error": "no face in source photo"}, status_code=400)
    if not tgt_faces:
        return JSONResponse({"error": "no face in target image"}, status_code=400)
    result = tgt.copy()
    for face in tgt_faces:
        result = swapper.get(result, face, src_faces[0], paste_back=True)
    ok, buf = cv2.imencode(".jpg", result, [cv2.IMWRITE_JPEG_QUALITY, 92])
    return Response(content=buf.tobytes(), media_type="image/jpeg")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 7860)))
