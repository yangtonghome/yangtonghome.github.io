# -*- coding: utf-8 -*-
"""Generate authentic-looking Northern Song shop signage and hanging banner textures."""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(BASE, 'assets', 'signs')
os.makedirs(OUT, exist_ok=True)
BRUSH = os.path.join(BASE, 'assets', 'fonts', 'Bakudai-Regular.ttf')
KAI = os.path.join(BASE, 'assets', 'fonts', 'LXGWWenKaiTC-Regular.ttf')