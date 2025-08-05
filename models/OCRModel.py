# -*- coding: utf-8 -*-

from typing import List, Set, Optional

from pydantic import BaseModel


class OCRModel(BaseModel):
    coordinate: List  # 图像坐标
    result: Set


class Base64PostModel(BaseModel):
    base64_str: str  # base64字符串
    lang: Optional[str] = None  # OCR 语言参数


class FileUploadModel(BaseModel):
    lang: Optional[str] = None  # OCR 语言参数
