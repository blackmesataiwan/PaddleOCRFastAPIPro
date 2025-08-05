# -*- coding: utf-8 -*-

from fastapi import APIRouter, HTTPException, UploadFile, status, Query
from models.OCRModel import *
from models.RestfulModel import *
from paddleocr import PaddleOCR
from utils.ImageHelper import base64_to_ndarray, bytes_to_ndarray
import requests
import os
import threading
import gc
from typing import Optional

OCR_LANGUAGE = os.environ.get("OCR_LANGUAGE", "ch")

router = APIRouter(prefix="/ocr", tags=["OCR"])

# 全域變數管理 OCR 實例和當前語言
_ocr_instance = None
_current_lang = None
_ocr_lock = threading.Lock()


def get_ocr_instance(lang: str = None):
    """獲取 OCR 實例，支援語言切換和記憶體管理"""
    global _ocr_instance, _current_lang
    
    target_lang = lang if lang else OCR_LANGUAGE
    
    # 如果語言沒有變化且實例存在，直接返回
    if _ocr_instance is not None and _current_lang == target_lang:
        return _ocr_instance
    
    # 語言有變化或實例不存在，需要重新建立
    if _ocr_instance is not None:
        # 釋放舊實例記憶體
        del _ocr_instance
        gc.collect()
    
    # 建立新實例
    _ocr_instance = PaddleOCR(use_angle_cls=True, lang=target_lang)
    _current_lang = target_lang
    
    return _ocr_instance


@router.get('/predict-by-path', response_model=RestfulModel, summary="识别本地图片")
def predict_by_path(image_path: str, lang: Optional[str] = Query(None, description="OCR 语言 (如: ch, en, etc.)")):
    with _ocr_lock:  # 確保同時只能執行一個 OCR 任務
        ocr = get_ocr_instance(lang)
        result = ocr.predict(input=image_path)
        restfulModel = RestfulModel(
            resultcode=200, message="Success", data=[x.json for x in result], cls=OCRModel)
        return restfulModel


@router.post('/predict-by-base64', response_model=RestfulModel, summary="识别 Base64 数据")
def predict_by_base64(base64model: Base64PostModel):
    with _ocr_lock:  # 確保同時只能執行一個 OCR 任務
        ocr = get_ocr_instance(base64model.lang)
        img = base64_to_ndarray(base64model.base64_str)
        result = ocr.predict(input=img)
        restfulModel = RestfulModel(
            resultcode=200, message="Success", data=[x.json for x in result], cls=OCRModel)
        return restfulModel


@router.post('/predict-by-file', response_model=RestfulModel, summary="识别上传文件")
async def predict_by_file(file: UploadFile, lang: Optional[str] = Query(None, description="OCR 语言 (如: ch, en, etc.)")):
    with _ocr_lock:  # 確保同時只能執行一個 OCR 任務
        restfulModel: RestfulModel = RestfulModel()
        if file.filename.endswith((".jpg", ".png")):  # 只处理常见格式图片
            restfulModel.resultcode = 200
            restfulModel.message = file.filename
            file_data = file.file
            file_bytes = file_data.read()
            img = bytes_to_ndarray(file_bytes)
            ocr = get_ocr_instance(lang)
            result = ocr.predict(input=img)
            restfulModel.data = [x.json for x in result]
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="请上传 .jpg 或 .png 格式图片"
            )
        return restfulModel


@router.get('/predict-by-url', response_model=RestfulModel, summary="识别图片 URL")
async def predict_by_url(imageUrl: str, lang: Optional[str] = Query(None, description="OCR 语言 (如: ch, en, etc.)")):
    with _ocr_lock:  # 確保同時只能執行一個 OCR 任務
        restfulModel: RestfulModel = RestfulModel()
        response = requests.get(imageUrl)
        image_bytes = response.content
        if image_bytes.startswith(b"\xff\xd8\xff") or image_bytes.startswith(b"\x89PNG\r\n\x1a\n"):  # 只处理常见格式图片 (jpg / png)
            restfulModel.resultcode = 200
            img = bytes_to_ndarray(image_bytes)
            ocr = get_ocr_instance(lang)
            result = ocr.predict(input=img)
            restfulModel.data = [x.json for x in result]
            restfulModel.message = "Success"
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="请上传 .jpg 或 .png 格式图片"
            )
        return restfulModel
