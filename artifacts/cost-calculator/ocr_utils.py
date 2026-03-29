import os
import base64
import json
from openai import OpenAI

def get_openai_client():
    base_url = os.environ.get("AI_INTEGRATIONS_OPENAI_BASE_URL")
    api_key = os.environ.get("AI_INTEGRATIONS_OPENAI_API_KEY", "dummy")
    if base_url:
        return OpenAI(base_url=base_url, api_key=api_key)
    return OpenAI(api_key=api_key)


def image_to_base64(image_bytes: bytes) -> str:
    return base64.b64encode(image_bytes).decode("utf-8")


def extract_invoice_from_image(image_bytes: bytes, invoice_type: str = "شراء") -> dict:
    """
    Use GPT-4o vision to extract invoice data from an image.
    Returns dict with: invoice_number, party_name, date, items, subtotal, discount, tax_pct, total, notes
    """
    client = get_openai_client()
    b64 = image_to_base64(image_bytes)

    system_prompt = """أنت مساعد متخصص في استخراج بيانات الفواتير التجارية.
    استخرج البيانات بدقة من صورة الفاتورة وأعدها بصيغة JSON فقط بدون أي نص إضافي.
    """

    user_prompt = f"""استخرج بيانات هذه الفاتورة ({invoice_type}) وأعدها بصيغة JSON التالية:
{{
  "invoice_number": "رقم الفاتورة أو فارغ",
  "party_name": "اسم المورد أو العميل",
  "date": "التاريخ بصيغة YYYY-MM-DD",
  "items": [
    {{
      "product_name": "اسم الصنف",
      "qty": رقم,
      "unit": "الوحدة مثل كجم أو قطعة أو لتر",
      "unit_price": رقم,
      "total": رقم
    }}
  ],
  "subtotal": رقم,
  "discount": رقم أو 0,
  "tax_pct": نسبة_الضريبة_المئوية أو 0,
  "total": رقم,
  "notes": "أي ملاحظات"
}}

مهم جداً: أعد JSON فقط بدون أي شرح أو نص خارج الـ JSON.
إذا كان الحقل غير موجود في الفاتورة، استخدم القيمة الافتراضية (0 للأرقام، فارغ للنصوص).
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{b64}",
                                "detail": "high"
                            }
                        },
                        {"type": "text", "text": user_prompt}
                    ]
                }
            ],
            max_completion_tokens=2000
        )
        raw = response.choices[0].message.content.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        data = json.loads(raw)
        if "items" not in data:
            data["items"] = []
        for key in ["subtotal","discount","tax_pct","total"]:
            if key not in data:
                data[key] = 0
        return {"success": True, "data": data}
    except json.JSONDecodeError as e:
        return {"success": False, "error": f"خطأ في تحليل البيانات المستخرجة: {str(e)}", "raw": raw if 'raw' in dir() else ""}
    except Exception as e:
        return {"success": False, "error": str(e)}
