import os
import traceback
from functools import wraps
from collections import Counter

from flask import (
    Flask,
    request,
    render_template,
    jsonify,
    session,
    redirect,
    url_for
)

from dotenv import load_dotenv

from backend.database import init_db
from backend.models import create_tables
from backend.seed import seed_schemes
from backend.scheme_service import get_all_schemes
from backend.recommendation import categorize_schemes
from backend.user_service import save_user
from backend.ai_service import explain_recommendations
from backend import auth_service
from backend import dashboard_service


# =========================================================
# ENVIRONMENT
# =========================================================

load_dotenv()


# =========================================================
# FLASK APP
# =========================================================

app = Flask(__name__)

app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    "dev-only-change-me"
)


# =========================================================
# LANGUAGES
# =========================================================

LANG_NAMES = {
    "en": "English",
    "hi": "हिंदी",
    "pa": "ਪੰਜਾਬੀ",
    "gu": "ગુજરાતી",
    "mr": "मराठी",
    "ta": "தமிழ்",
    "te": "తెలుగు",
    "ml": "മലയാളം",
}

VALID_LANGS = tuple(LANG_NAMES.keys())


# =========================================================
# TRANSLATIONS
# =========================================================

TRANSLATIONS = {

    "en": {

        "brand_tag":
            "Find Your Direction",

        "badge":
            "✦ Find Your Direction",

        "hero_title_1":
            "Discover benefits",

        "hero_title_2":
            "meant for you.",

        "hero_sub":
            "Tell us a little about your household. DISHA will identify "
            "relevant government benefits and show you what to do next.",

        "form_title":
            "Tell us about yourself",

        "form_sub":
            "The more information you provide, the more accurately "
            "we can match benefits.",

        "label_name": "Full name",
        "label_age": "Age",
        "label_gender": "Gender",
        "label_state": "State",
        "label_income": "Annual household income (₹)",
        "label_category": "Category",
        "label_occupation": "Occupation",
        "label_disability": "Person with disability?",
        "label_documents": "Documents you currently have",

        "submit_btn":
            "Discover my benefits →",

        "result_kicker":
            "✦ Your Benefit Opportunity Map",

        "result_title_some":
            "There's {n} benefit{plural} within reach.",

        "result_title_none":
            "No direct matches yet — see what's blocking the rest below.",

        "result_copy":
            "DISHA found relevant opportunities and grouped them into "
            "what you can access, what's blocked, and what needs a closer look.",

        "map_accessible_title":
            "Accessible benefits",

        "map_accessible_copy":
            "You appear to meet the current requirements.",

        "map_blocked_title":
            "Blocked benefits",

        "map_blocked_copy":
            "A missing requirement is stopping access.",

        "map_notfit_title":
            "Not a fit right now",

        "map_notfit_copy":
            "Category, state, or occupation doesn't match.",

        "nba_kicker":
            "01 · Next Best Action",

        "nba_copy":
            "This single step could potentially unlock "
            "<strong>{n} relevant benefit{plural}</strong> "
            "for this household.",

        "unlocks_label":
            "Unlocks the following:",

        "why_title":
            "Why this action?",

        "why_copy":
            "DISHA looks for dependencies between benefits "
            "instead of simply giving you a giant list of schemes.",

        "current_blocker":
            "Your current blocker",

        "next_title":
            "What happens next?",

        "ai_title":
            "In plain language",

        "ai_sub":
            "Generated from your results — the schemes and reasons "
            "above are unaffected.",

        "accessible_title":
            "Accessible benefits",

        "accessible_sub":
            "Schemes you appear to qualify for right now, best match first.",

        "match_score":
            "Match Score",

        "benefit_label":
            "Benefit",

        "why_qualify_label":
            "Why you may qualify",

        "documents_label":
            "Documents",

        "no_accessible_title":
            "No fully-accessible schemes found",

        "no_accessible_copy":
            "Check the Blocked benefits section below — "
            "one small change might unlock some.",

        "blocked_title":
            "Blocked benefits",

        "blocked_sub":
            "You're blocked by exactly one requirement on each "
            "of these — the highest-value next steps.",

        "footer_note":
            "Prototype · DISHA Benefit Opportunity Map",

        "error_title":
            "Something went wrong",

        "error_copy":
            "We couldn't process your request just now. "
            "Please check your details and try again."
    },


    "hi": {

        "brand_tag":
            "अपनी दिशा खोजें",

        "badge":
            "✦ अपनी दिशा खोजें",

        "hero_title_1":
            "लाभ खोजें",

        "hero_title_2":
            "जो आपके लिए हैं।",

        "hero_sub":
            "अपने परिवार के बारे में थोड़ी जानकारी दें। DISHA "
            "प्रासंगिक सरकारी लाभों की पहचान करेगा और अगला कदम बताएगा।",

        "form_title":
            "अपने बारे में बताएं",

        "form_sub":
            "आप जितनी अधिक जानकारी देंगे, हम उतनी ही सटीकता से "
            "लाभ मिला पाएंगे।",

        "label_name": "पूरा नाम",
        "label_age": "आयु",
        "label_gender": "लिंग",
        "label_state": "राज्य",
        "label_income": "वार्षिक घरेलू आय (₹)",
        "label_category": "श्रेणी",
        "label_occupation": "व्यवसाय",
        "label_disability": "विकलांग व्यक्ति?",
        "label_documents": "आपके पास मौजूद दस्तावेज़",

        "submit_btn":
            "मेरे लाभ खोजें →",

        "result_kicker":
            "✦ आपका लाभ अवसर मानचित्र",

        "result_title_some":
            "आपकी पहुंच में {n} लाभ हैं।",

        "result_title_none":
            "अभी कोई सीधा मिलान नहीं — नीचे देखें क्या रोक रहा है।",

        "result_copy":
            "DISHA ने प्रासंगिक अवसर ढूंढे और उन्हें सुलभ, "
            "अवरुद्ध और समीक्षा योग्य लाभों में बांटा।",

        "map_accessible_title":
            "सुलभ लाभ",

        "map_accessible_copy":
            "आप वर्तमान आवश्यकताओं को पूरा करते दिख रहे हैं।",

        "map_blocked_title":
            "अवरुद्ध लाभ",

        "map_blocked_copy":
            "एक छूटी हुई आवश्यकता पहुंच रोक रही है।",

        "map_notfit_title":
            "अभी उपयुक्त नहीं",

        "map_notfit_copy":
            "श्रेणी, राज्य, या व्यवसाय मेल नहीं खाता।",

        "nba_kicker":
            "01 · अगला सर्वश्रेष्ठ कदम",

        "nba_copy":
            "यह एक कदम इस परिवार के लिए "
            "<strong>{n} प्रासंगिक लाभ</strong> अनलॉक कर सकता है।",

        "unlocks_label":
            "निम्नलिखित को अनलॉक करता है:",

        "why_title":
            "यह कदम क्यों?",

        "why_copy":
            "DISHA योजनाओं के बीच निर्भरताएं खोजता है।",

        "current_blocker":
            "आपकी वर्तमान बाधा",

        "next_title":
            "आगे क्या होगा?",

        "ai_title":
            "सरल भाषा में",

        "ai_sub":
            "आपके परिणामों से तैयार किया गया।",

        "accessible_title":
            "सुलभ लाभ",

        "accessible_sub":
            "वे योजनाएं जिनके लिए आप अभी योग्य दिख रहे हैं।",

        "match_score":
            "मिलान स्कोर",

        "benefit_label":
            "लाभ",

        "why_qualify_label":
            "आप क्यों योग्य हो सकते हैं",

        "documents_label":
            "दस्तावेज़",

        "no_accessible_title":
            "कोई पूर्णतः सुलभ योजना नहीं मिली",

        "no_accessible_copy":
            "नीचे अवरुद्ध लाभ अनुभाग देखें।",

        "blocked_title":
            "अवरुद्ध लाभ",

        "blocked_sub":
            "एक आवश्यकता इन योजनाओं को रोक रही है।",

        "footer_note":
            "प्रोटोटाइप · DISHA लाभ अवसर मानचित्र"
    },


    "mr": {

        "brand_tag":
            "तुमची दिशा शोधा",

        "badge":
            "✦ तुमची दिशा शोधा",

        "hero_title_1":
            "लाभ शोधा",

        "hero_title_2":
            "जे तुमच्यासाठी आहेत.",

        "hero_sub":
            "तुमच्या कुटुंबाबद्दल थोडी माहिती द्या. DISHA "
            "संबंधित सरकारी लाभ ओळखेल आणि पुढचे पाऊल दाखवेल.",

        "form_title":
            "तुमच्याबद्दल सांगा",

        "form_sub":
            "तुम्ही जितकी अधिक माहिती द्याल, तितक्याच अचूकपणे "
            "आम्ही लाभ जुळवू शकू.",

        "label_name": "पूर्ण नाव",
        "label_age": "वय",
        "label_gender": "लिंग",
        "label_state": "राज्य",
        "label_income": "वार्षिक कौटुंबिक उत्पन्न (₹)",
        "label_category": "प्रवर्ग",
        "label_occupation": "व्यवसाय",
        "label_disability": "दिव्यांग व्यक्ती?",
        "label_documents": "तुमच्याकडे असलेली कागदपत्रे",

        "submit_btn":
            "माझे लाभ शोधा →",

        "result_kicker":
            "✦ तुमचा लाभ संधी नकाशा",

        "result_title_some":
            "तुमच्या आवाक्यात {n} लाभ आहेत.",

        "result_title_none":
            "अद्याप थेट जुळणी नाही — खाली काय अडवत आहे ते पहा.",

        "result_copy":
            "DISHA ने संबंधित संधी शोधून त्या उपलब्ध, "
            "अडलेल्या आणि योग्य नसलेल्या गटांमध्ये विभागल्या.",

        "map_accessible_title":
            "उपलब्ध लाभ",

        "map_accessible_copy":
            "तुम्ही सध्याच्या गरजा पूर्ण करत असल्याचे दिसते.",

        "map_blocked_title":
            "अडलेले लाभ",

        "map_blocked_copy":
            "एक राहिलेली गरज प्रवेश थांबवत आहे.",

        "map_notfit_title":
            "सध्या योग्य नाही",

        "map_notfit_copy":
            "प्रवर्ग, राज्य किंवा व्यवसाय जुळत नाही.",

        "nba_kicker":
            "01 · पुढील सर्वोत्तम पाऊल",

        "nba_copy":
            "हे एक पाऊल या कुटुंबासाठी "
            "<strong>{n} संबंधित लाभ</strong> उघडू शकते.",

        "unlocks_label":
            "खालील गोष्टी उघडते:",

        "why_title":
            "हे पाऊल का?",

        "why_copy":
            "DISHA लाभांमधील परस्परावलंबन शोधते.",

        "current_blocker":
            "तुमचा सध्याचा अडथळा",

        "next_title":
            "पुढे काय होईल?",

        "ai_title":
            "सोप्या भाषेत",

        "ai_sub":
            "तुमच्या निकालांवरून तयार केलेले.",

        "accessible_title":
            "उपलब्ध लाभ",

        "accessible_sub":
            "ज्या योजनांसाठी तुम्ही आत्ता पात्र दिसता.",

        "match_score":
            "जुळणी गुण",

        "benefit_label":
            "लाभ",

        "why_qualify_label":
            "तुम्ही का पात्र असू शकता",

        "documents_label":
            "कागदपत्रे",

        "no_accessible_title":
            "पूर्णपणे उपलब्ध योजना सापडली नाही",

        "no_accessible_copy":
            "खालील अडलेले लाभ विभाग पहा.",

        "blocked_title":
            "अडलेले लाभ",

        "blocked_sub":
            "एक गरज या योजनांना अडवत आहे.",

        "footer_note":
            "प्रोटोटाइप · DISHA लाभ संधी नकाशा"
    },


    "pa": {

        "brand_tag":
            "ਆਪਣੀ ਦਿਸ਼ਾ ਲੱਭੋ",

        "badge":
            "✦ ਆਪਣੀ ਦਿਸ਼ਾ ਲੱਭੋ",

        "hero_title_1":
            "ਲਾਭ ਖੋਜੋ",

        "hero_title_2":
            "ਜੋ ਤੁਹਾਡੇ ਲਈ ਹਨ।",

        "hero_sub":
            "ਸਾਨੂੰ ਆਪਣੇ ਪਰਿਵਾਰ ਬਾਰੇ ਥੋੜੀ ਜਾਣਕਾਰੀ ਦਿਓ। DISHA "
            "ਸੰਬੰਧਿਤ ਸਰਕਾਰੀ ਲਾਭਾਂ ਦੀ ਪਛਾਣ ਕਰੇਗਾ ਅਤੇ ਅਗਲਾ ਕਦਮ ਦੱਸੇਗਾ।",

        "form_title":
            "ਆਪਣੇ ਬਾਰੇ ਦੱਸੋ",

        "form_sub":
            "ਜਿੰਨੀ ਜ਼ਿਆਦਾ ਜਾਣਕਾਰੀ ਤੁਸੀਂ ਦਿਓਗੇ, ਓਨਾ ਹੀ ਸਹੀ ਅਸੀਂ "
            "ਲਾਭ ਮਿਲਾ ਸਕਾਂਗੇ।",

        "label_name": "ਪੂਰਾ ਨਾਮ",
        "label_age": "ਉਮਰ",
        "label_gender": "ਲਿੰਗ",
        "label_state": "ਰਾਜ",
        "label_income": "ਸਲਾਨਾ ਘਰੇਲੂ ਆਮਦਨ (₹)",
        "label_category": "ਸ਼੍ਰੇਣੀ",
        "label_occupation": "ਕਿੱਤਾ",
        "label_disability": "ਅਪੰਗਤਾ ਵਾਲਾ ਵਿਅਕਤੀ?",
        "label_documents": "ਤੁਹਾਡੇ ਕੋਲ ਮੌਜੂਦ ਦਸਤਾਵੇਜ਼",

        "submit_btn":
            "ਮੇਰੇ ਲਾਭ ਲੱਭੋ →",

        "footer_note":
            "ਪ੍ਰੋਟੋਟਾਈਪ · DISHA ਲਾਭ ਮੌਕਾ ਨਕਸ਼ਾ",

        "error_title":
            "ਕੁਝ ਗਲਤ ਹੋ ਗਿਆ"
    },


    "gu": {

        "brand_tag":
            "તમારી દિશા શોધો",

        "badge":
            "✦ તમારી દિશા શોધો",

        "hero_title_1":
            "લાભ શોધો",

        "hero_title_2":
            "જે તમારા માટે છે.",

        "hero_sub":
            "તમારા ઘર વિશે થોડી માહિતી આપો. DISHA સંબંધિત "
            "સરકારી લાભો ઓળખશે અને આગળનું પગલું બતાવશે.",

        "form_title":
            "તમારા વિશે જણાવો",

        "form_sub":
            "તમે જેટલી વધુ માહિતી આપશો, અમે તેટલી જ ચોકસાઈથી "
            "લાભ મેળવી શકીશું.",

        "label_name": "પૂરું નામ",
        "label_age": "ઉંમર",
        "label_gender": "લિંગ",
        "label_state": "રાજ્ય",
        "label_income": "વાર્ષિક ઘરગથ્થુ આવક (₹)",
        "label_category": "શ્રેણી",
        "label_occupation": "વ્યવસાય",
        "label_disability": "વિકલાંગ વ્યક્તિ?",
        "label_documents": "તમારી પાસે રહેલા દસ્તાવેજો",

        "submit_btn":
            "મારા લાભ શોધો →",

        "footer_note":
            "પ્રોટોટાઇપ · DISHA લાભ તક નકશો",

        "error_title":
            "કંઈક ખોટું થયું"
    },


    "ta": {

        "brand_tag":
            "உங்கள் திசையைக் கண்டறியவும்",

        "badge":
            "✦ உங்கள் திசையைக் கண்டறியவும்",

        "hero_title_1":
            "பலன்களைக் கண்டறியுங்கள்",

        "hero_title_2":
            "உங்களுக்கானவை.",

        "hero_sub":
            "உங்கள் குடும்பத்தைப் பற்றி சிறிது தகவல் தரவும். "
            "DISHA தொடர்புடைய அரசு நலத்திட்டங்களை கண்டறிந்து "
            "அடுத்த படியை காட்டும்.",

        "form_title":
            "உங்களைப் பற்றி சொல்லுங்கள்",

        "form_sub":
            "நீங்கள் அளிக்கும் தகவல் அதிகமாக இருந்தால், பலன்களை "
            "இன்னும் துல்லியமாக பொருத்த முடியும்.",

        "label_name": "முழு பெயர்",
        "label_age": "வயது",
        "label_gender": "பாலினம்",
        "label_state": "மாநிலம்",
        "label_income": "ஆண்டு குடும்ப வருமானம் (₹)",
        "label_category": "பிரிவு",
        "label_occupation": "தொழில்",
        "label_disability": "மாற்றுத்திறனாளியா?",
        "label_documents": "உங்களிடம் உள்ள ஆவணங்கள்",

        "submit_btn":
            "எனது பலன்களைக் கண்டறியவும் →",

        "footer_note":
            "முன்மாதிரி · DISHA பலன் வாய்ப்பு வரைபடம்",

        "error_title":
            "ஏதோ தவறு நடந்தது"
    },


    "te": {

        "brand_tag":
            "మీ దిశను కనుగొనండి",

        "badge":
            "✦ మీ దిశను కనుగొనండి",

        "hero_title_1":
            "ప్రయోజనాలను కనుగొనండి",

        "hero_title_2":
            "మీ కోసం ఉన్నవి.",

        "hero_sub":
            "మీ కుటుంబం గురించి కొంచెం చెప్పండి. DISHA సంబంధిత "
            "ప్రభుత్వ పథకాలను గుర్తించి తదుపరి అడుగును చూపిస్తుంది.",

        "form_title":
            "మీ గురించి చెప్పండి",

        "form_sub":
            "మీరు ఇచ్చే సమాచారం ఎంత ఎక్కువ ఉంటే, ప్రయోజనాలను "
            "అంత ఖచ్చితంగా సరిపోల్చగలం.",

        "label_name": "పూర్తి పేరు",
        "label_age": "వయస్సు",
        "label_gender": "లింగం",
        "label_state": "రాష్ట్రం",
        "label_income": "వార్షిక కుటుంబ ఆదాయం (₹)",
        "label_category": "వర్గం",
        "label_occupation": "వృత్తి",
        "label_disability": "వికలాంగుడు/రాలు?",
        "label_documents": "మీ వద్ద ఉన్న పత్రాలు",

        "submit_btn":
            "నా ప్రయోజనాలను కనుగొనండి →",

        "footer_note":
            "ప్రోటోటైప్ · DISHA ప్రయోజన అవకాశ మ్యాప్",

        "error_title":
            "ఏదో తప్పు జరిగింది"
    },


    "ml": {

        "brand_tag":
            "നിങ്ങളുടെ ദിശ കണ്ടെത്തുക",

        "badge":
            "✦ നിങ്ങളുടെ ദിശ കണ്ടെത്തുക",

        "hero_title_1":
            "ആനുകൂല്യങ്ങൾ കണ്ടെത്തുക",

        "hero_title_2":
            "നിങ്ങൾക്കായുള്ളവ.",

        "hero_sub":
            "നിങ്ങളുടെ കുടുംബത്തെക്കുറിച്ച് അൽപ്പം പറയൂ. DISHA "
            "പ്രസക്തമായ സർക്കാർ ആനുകൂല്യങ്ങൾ കണ്ടെത്തി അടുത്ത "
            "ഘട്ടം കാണിക്കും.",

        "form_title":
            "നിങ്ങളെക്കുറിച്ച് പറയൂ",

        "form_sub":
            "നിങ്ങൾ നൽകുന്ന വിവരങ്ങൾ കൂടുതൽ ആണെങ്കിൽ, ആനുകൂല്യങ്ങൾ "
            "കൂടുതൽ കൃത്യമായി പൊരുത്തപ്പെടുത്താൻ കഴിയും.",

        "label_name": "മുഴുവൻ പേര്",
        "label_age": "പ്രായം",
        "label_gender": "ലിംഗം",
        "label_state": "സംസ്ഥാനം",
        "label_income": "വാർഷിക കുടുംബ വരുമാനം (₹)",
        "label_category": "വിഭാഗം",
        "label_occupation": "തൊഴിൽ",
        "label_disability": "വൈകല്യമുള്ള വ്യക്തിയാണോ?",
        "label_documents": "നിങ്ങളുടെ പക്കലുള്ള രേഖകൾ",

        "submit_btn":
            "എന്റെ ആനുകൂല്യങ്ങൾ കണ്ടെത്തുക →",

        "footer_note":
            "പ്രോട്ടോടൈപ്പ് · DISHA ആനുകൂല്യ അവസര മാപ്പ്",

        "error_title":
            "എന്തോ പിശക് സംഭവിച്ചു"
    }
}


# =========================================================
# NEXT BEST ACTION
# =========================================================

NEXT_ACTION_COPY = {

    "income": {

        "en": {
            "title": "Get an Income Certificate",
            "steps": [
                "Prepare: Aadhaar + address proof",
                "Apply through the official state process",
                "Use an authorised service point if needed"
            ]
        },

        "hi": {
            "title": "आय प्रमाण पत्र प्राप्त करें",
            "steps": [
                "तैयार करें: आधार + पते का प्रमाण",
                "आधिकारिक राज्य प्रक्रिया का पालन करें",
                "आवश्यकता होने पर अधिकृत सेवा केंद्र से सहायता लें"
            ]
        },

        "mr": {
            "title": "उत्पन्न प्रमाणपत्र मिळवा",
            "steps": [
                "तयार करा: आधार + पत्त्याचा पुरावा",
                "अधिकृत राज्य प्रक्रियेचे अनुसरण करा",
                "गरज असल्यास अधिकृत सेवा केंद्राची मदत घ्या"
            ]
        }
    },


    "age": {

        "en": {
            "title": "Wait until you meet the age requirement",
            "steps": [
                "No document is needed for this requirement",
                "Check again when you are closer to the eligible age"
            ]
        },

        "hi": {
            "title": "आयु आवश्यकता पूरी होने तक प्रतीक्षा करें",
            "steps": [
                "इस आवश्यकता के लिए किसी दस्तावेज़ की आवश्यकता नहीं है",
                "योग्य आयु के करीब फिर से जांचें"
            ]
        },

        "mr": {
            "title": "वयाची अट पूर्ण होईपर्यंत प्रतीक्षा करा",
            "steps": [
                "या आवश्यकतेसाठी कोणत्याही कागदपत्राची गरज नाही",
                "पात्र वयाच्या जवळ पुन्हा तपासा"
            ]
        }
    },


    "default": {

        "en": {
            "title": "Resolve this requirement",
            "steps": [
                "Check the specific scheme requirements",
                "Prepare the required document or information",
                "Apply through the official scheme process"
            ]
        },

        "hi": {
            "title": "इस आवश्यकता को पूरा करें",
            "steps": [
                "संबंधित योजना की आवश्यकताएं देखें",
                "आवश्यक दस्तावेज़ या जानकारी तैयार करें",
                "आधिकारिक योजना प्रक्रिया के माध्यम से आवेदन करें"
            ]
        },

        "mr": {
            "title": "ही गरज पूर्ण करा",
            "steps": [
                "संबंधित योजनेच्या आवश्यकता तपासा",
                "आवश्यक कागदपत्रे किंवा माहिती तयार करा",
                "अधिकृत योजनेच्या प्रक्रियेद्वारे अर्ज करा"
            ]
        }
    }
}


# =========================================================
# LANGUAGE
# =========================================================

def get_lang():

    lang = request.args.get("lang")

    if lang in VALID_LANGS:
        session["lang"] = lang

    return session.get("lang", "en")


# =========================================================
# AUTHENTICATION HELPERS
# =========================================================

def login_required(view_func):
    """Redirects to /login if there's no logged-in account in the
    session. Does NOT affect the existing anonymous '/' quick-check
    flow at all - that keeps working with no login required, exactly
    as before."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):

        if not session.get("account_id"):
            return redirect(url_for("login", next=request.path))

        return view_func(*args, **kwargs)

    return wrapped


def current_account_id():
    return session.get("account_id")


@app.context_processor
def inject_current_account():
    """Makes `current_account` available in every template
    automatically, so e.g. results.html can show a 'save this scheme'
    button only when someone is actually logged in, without every
    single route remembering to pass it manually."""

    account_id = session.get("account_id")

    if not account_id:
        return {"current_account": None}

    account = auth_service.get_account(account_id)

    return {"current_account": account}


# =========================================================
# SAFE FUNCTION CALL
# =========================================================

def _safe_call(fn, *args, **kwargs):

    try:
        return fn(*args, **kwargs)

    except TypeError:

        try:
            return fn(*args)

        except TypeError:

            return fn()


# =========================================================
# NORMALIZE RECOMMENDATIONS
# =========================================================

def normalize_recommendations(categorized):
    """
    backend.recommendation.categorize_schemes() returns the keys
    'accessible', 'blocked', 'not_relevant'. Older/alternate versions
    of that function might use 'qualified' or 'not_fit'/'notfit'
    instead, so all of those are accepted here as fallbacks.
    """

    if isinstance(categorized, dict):

        accessible = categorized.get(
            "accessible",
            categorized.get("qualified", [])
        ) or []

        blocked = categorized.get(
            "blocked",
            []
        ) or []

        not_fit = (
            categorized.get("not_relevant")
            if categorized.get("not_relevant") is not None
            else categorized.get(
                "not_fit",
                categorized.get("notfit", [])
            )
        ) or []

        return {
            "accessible": accessible,
            "blocked": blocked,
            "not_fit": not_fit
        }


    if isinstance(categorized, (list, tuple)):

        return {
            "accessible": list(categorized),
            "blocked": [],
            "not_fit": []
        }


    return {
        "accessible": [],
        "blocked": [],
        "not_fit": []
    }


# =========================================================
# CATEGORIZE SCHEMES
# =========================================================

def run_categorization(user, schemes):

    try:

        categorized = categorize_schemes(
            user,
            schemes
        )

    except TypeError:

        try:

            categorized = categorize_schemes(
                schemes,
                user
            )

        except TypeError:

            categorized = categorize_schemes(
                user
            )

    return normalize_recommendations(
        categorized
    )


# =========================================================
# NEXT BEST ACTION
# =========================================================

def compute_next_best_action(
    blocked,
    lang="en"
):

    if not blocked:
        return None


    blocker_counts = Counter(
        item.get(
            "blocker",
            "Other requirement"
        )

        for item in blocked

        if isinstance(item, dict)
    )


    if not blocker_counts:
        return None


    top_blocker, count = (
        blocker_counts.most_common(1)[0]
    )


    unlocked_schemes = [

        item.get(
            "name",
            item.get(
                "scheme",
                "Government scheme"
            )
        )

        for item in blocked

        if isinstance(item, dict)

        and item.get(
            "blocker",
            "Other requirement"
        ) == top_blocker
    ]


    blocker_text = str(
        top_blocker
    ).lower()


    if "income" in blocker_text:

        key = "income"

    elif "age" in blocker_text:

        key = "age"

    else:

        key = "default"


    language_copy = NEXT_ACTION_COPY.get(
        key,
        NEXT_ACTION_COPY["default"]
    )


    copy = language_copy.get(
        lang,
        language_copy["en"]
    )


    return {

        "blocker":
            top_blocker,

        "count":
            count,

        "schemes":
            unlocked_schemes,

        "title":
            copy["title"],

        "steps":
            copy["steps"]
    }


# =========================================================
# ELIGIBILITY PERCENTAGE (for the dashboard progress ring)
# =========================================================

def compute_eligibility_percentage(accessible, blocked):
    """
    What share of RELEVANT schemes (accessible + blocked) is the user
    already eligible for right now. 'not_fit' schemes are deliberately
    excluded from this - a scheme that's wrong for your state/category/
    occupation was never really "in reach" in the first place, so
    including it would understate progress on things the user could
    actually influence (like getting a missing document).
    """

    accessible_count = len(accessible) if accessible else 0
    blocked_count = len(blocked) if blocked else 0

    relevant_total = accessible_count + blocked_count

    if relevant_total == 0:
        # No relevant schemes at all either way - nothing to show a
        # percentage of, so this is a "not applicable" case rather
        # than a 0% or 100% claim.
        return None

    percentage = round((accessible_count / relevant_total) * 100)

    return percentage


# =========================================================
# DOCUMENT CHECKLIST (per blocked scheme, what's owned vs missing)
# =========================================================

def _normalize_doc_name(name):
    return name.strip().lower()


def _is_document_owned(required_doc, documents_owned_normalized):
    """
    Permissive match: treats 'Income Cert' as matching 'Income
    Certificate' in either direction, since rural users may type
    shortened or slightly different names for the same document
    than what a scheme's official requirements list uses. This is a
    simple substring match, not fuzzy/NLP matching - good enough to
    demo the concept, worth revisiting with real data later.
    """

    required_norm = _normalize_doc_name(required_doc)

    if not required_norm:
        return False

    for owned_doc in documents_owned_normalized:
        if not owned_doc:
            continue
        if owned_doc in required_norm or required_norm in owned_doc:
            return True

    return False


def compute_document_checklists(blocked, documents_owned):
    """
    Mutates each blocked-scheme dict in place, adding a
    'document_checklist' key: a list of
        {"name": <document name>, "owned": True/False}
    built by cross-referencing the scheme's required documents
    against the documents the user said they already have.
    """

    if not blocked:
        return blocked

    documents_owned = documents_owned or []
    owned_normalized = [_normalize_doc_name(d) for d in documents_owned if d]

    for scheme in blocked:

        if not isinstance(scheme, dict):
            continue

        raw_documents = scheme.get("documents", "") or ""

        required_docs = [
            doc.strip()
            for doc in raw_documents.split(",")
            if doc.strip()
        ]

        checklist = [
            {
                "name": doc,
                "owned": _is_document_owned(doc, owned_normalized)
            }
            for doc in required_docs
        ]

        scheme["document_checklist"] = checklist

    return blocked


# =========================================================
# BUILD USER FROM FORM
# =========================================================

def build_user_from_form():

    name = request.form.get(
        "name",
        ""
    ).strip()


    age = request.form.get(
        "age",
        ""
    ).strip()


    state = request.form.get(
        "state",
        ""
    ).strip()


    gender = request.form.get(
        "gender",
        "ALL"
    ).strip() or "ALL"


    occupation = request.form.get(
        "occupation",
        ""
    ).strip()


    income = request.form.get(
        "annual_income",
        ""
    ).strip()


    category = request.form.get(
        "category",
        "ALL"
    ).strip() or "ALL"


    disability = request.form.get(
        "disability",
        "0"
    ).strip()


    # -----------------------------------------------------
    # DOCUMENTS
    # -----------------------------------------------------

    documents_raw = request.form.get(
        "documents_owned",
        ""
    ).strip()


    if documents_raw:

        documents = [
            document.strip()

            for document in documents_raw.split(",")

            if document.strip()
        ]

    else:

        documents = []


    # -----------------------------------------------------
    # VALIDATION
    # -----------------------------------------------------

    if not name:
        raise ValueError(
            "Name is required."
        )


    if not age:
        raise ValueError(
            "Age is required."
        )


    if not state:
        raise ValueError(
            "State is required."
        )


    if not income:
        raise ValueError(
            "Annual income is required."
        )


    try:

        age_value = int(age)

    except ValueError:

        raise ValueError(
            "Age must be a valid number."
        )


    if age_value < 0 or age_value > 120:

        raise ValueError(
            "Please enter a valid age."
        )


    try:

        income_value = float(income)

    except ValueError:

        raise ValueError(
            "Annual income must be a valid number."
        )


    if income_value < 0:

        raise ValueError(
            "Annual income cannot be negative."
        )


    try:

        disability_value = int(
            disability
        )

    except (
        ValueError,
        TypeError
    ):

        disability_value = 0


    return {

        "name":
            name,

        "age":
            age_value,

        "gender":
            gender,

        "state":
            state,

        "annual_income":
            income_value,

        "category":
            category,

        "occupation":
            occupation,

        "disability":
            disability_value,

        "documents_owned":
            documents
    }


# =========================================================
# SAVE USER
# =========================================================

def save_user_to_database(user):

    documents = user.get(
        "documents_owned",
        []
    )


    if isinstance(
        documents,
        list
    ):

        documents_string = ", ".join(
            documents
        )

    else:

        documents_string = str(
            documents
        )


    user_id = save_user(

        user["name"],

        user["age"],

        user["gender"],

        user["state"],

        user["annual_income"],

        user["category"],

        user["occupation"],

        user["disability"],

        documents_string
    )


    user["id"] = user_id


    return user


# =========================================================
# GENERATE RECOMMENDATIONS
# =========================================================

def generate_recommendations(user):

    schemes = _safe_call(
        get_all_schemes
    ) or []


    return run_categorization(
        user,
        schemes
    )


# =========================================================
# AI EXPLANATION
# =========================================================

def generate_ai_explanation(
    user,
    result,
    lang="en"
):
    """
    ai_service.explain_recommendations() expects a flat list of
    scheme dicts (name/score/description/benefit/reason) - i.e. the
    'accessible' bucket, NOT the whole {accessible, blocked, not_fit}
    dict. Passing the whole dict used to silently fail inside
    ai_service and always fall back to the placeholder text.
    """

    accessible = result.get("accessible", []) if isinstance(result, dict) else []

    try:

        explanation = explain_recommendations(
            user,
            accessible,
            lang
        )

        return explanation or ""

    except Exception:

        traceback.print_exc()

        return ""


# =========================================================
# AUTH: SIGNUP / LOGIN / LOGOUT
# =========================================================

@app.route(
    "/signup",
    methods=["GET", "POST"]
)
def signup():

    lang = get_lang()

    translations = TRANSLATIONS.get(lang, TRANSLATIONS["en"])

    if session.get("account_id"):
        return redirect(url_for("dashboard"))

    if request.method == "GET":

        return render_template(
            "signup.html",
            lang=lang,
            t=translations,
            lang_names=LANG_NAMES,
            error=None
        )

    full_name = request.form.get("full_name", "")
    contact = request.form.get("contact", "")
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    if password != confirm_password:

        return render_template(
            "signup.html",
            lang=lang,
            t=translations,
            lang_names=LANG_NAMES,
            error="Passwords do not match."
        )

    try:

        account_id = auth_service.create_account(
            full_name,
            contact,
            password
        )

        session["account_id"] = account_id

        return redirect(url_for("dashboard"))

    except auth_service.AccountError as exc:

        return render_template(
            "signup.html",
            lang=lang,
            t=translations,
            lang_names=LANG_NAMES,
            error=str(exc)
        )


@app.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    lang = get_lang()

    translations = TRANSLATIONS.get(lang, TRANSLATIONS["en"])

    if session.get("account_id"):
        return redirect(url_for("dashboard"))

    if request.method == "GET":

        return render_template(
            "login.html",
            lang=lang,
            t=translations,
            lang_names=LANG_NAMES,
            error=None
        )

    contact = request.form.get("contact", "")
    password = request.form.get("password", "")

    try:

        account = auth_service.authenticate(contact, password)

        session["account_id"] = account["id"]

        next_path = request.args.get("next")

        if next_path and next_path.startswith("/"):
            return redirect(next_path)

        return redirect(url_for("dashboard"))

    except auth_service.AccountError as exc:

        return render_template(
            "login.html",
            lang=lang,
            t=translations,
            lang_names=LANG_NAMES,
            error=str(exc)
        )


@app.route("/logout")
def logout():

    session.pop("account_id", None)

    return redirect(url_for("home"))


# =========================================================
# DASHBOARD
# =========================================================

@app.route("/dashboard")
@login_required
def dashboard():

    lang = get_lang()

    translations = TRANSLATIONS.get(lang, TRANSLATIONS["en"])

    account_id = current_account_id()

    account = auth_service.get_account(account_id)
    family_members = dashboard_service.get_family_members(account_id)
    history = dashboard_service.get_submissions_for_account(account_id)
    saved_schemes = dashboard_service.get_saved_schemes(account_id)

    return render_template(
        "dashboard.html",
        lang=lang,
        t=translations,
        lang_names=LANG_NAMES,
        account=account,
        family_members=family_members,
        history=history,
        saved_schemes=saved_schemes,
        error=None
    )


@app.route("/dashboard/summary")
@login_required
def dashboard_summary():
    """
    Lightweight JSON used by the slide-out dashboard drawer (see
    templates/_dashboard_drawer.html) so it can show a quick snapshot
    without navigating away from whatever page the person is on.
    """

    account_id = current_account_id()

    account = auth_service.get_account(account_id)
    family_members = dashboard_service.get_family_members(account_id)
    history = dashboard_service.get_submissions_for_account(account_id)
    saved_schemes = dashboard_service.get_saved_schemes(account_id)

    return jsonify({
        "full_name": account["full_name"] if account else "",
        "family_member_count": len(family_members),
        "submission_count": len(history),
        "saved_scheme_count": len(saved_schemes),
        "recent_history": history[:3],
    })


@app.route(
    "/dashboard/submit",
    methods=["POST"]
)
@login_required
def dashboard_submit():

    lang = get_lang()
    account_id = current_account_id()

    try:

        user = build_user_from_form()

        family_member_id = request.form.get("family_member_id", "").strip()
        family_member_name = request.form.get("family_member_name", "").strip() or None

        family_member_id = int(family_member_id) if family_member_id.isdigit() else None

        result = generate_recommendations(user)

        accessible = result.get("accessible", [])
        blocked = result.get("blocked", [])
        not_fit = result.get("not_fit", [])

        eligibility_percentage = compute_eligibility_percentage(accessible, blocked)
        blocked = compute_document_checklists(blocked, user.get("documents_owned", []))

        submission_id = dashboard_service.save_submission(
            account_id,
            family_member_id,
            family_member_name,
            user,
            {
                "accessible": accessible,
                "blocked": blocked,
                "not_fit": not_fit,
                "eligibility_percentage": eligibility_percentage
            }
        )

        return redirect(url_for("dashboard_view_submission", submission_id=submission_id))

    except Exception as exc:

        traceback.print_exc()

        translations = TRANSLATIONS.get(lang, TRANSLATIONS["en"])
        account = auth_service.get_account(account_id)
        family_members = dashboard_service.get_family_members(account_id)
        history = dashboard_service.get_submissions_for_account(account_id)
        saved_schemes = dashboard_service.get_saved_schemes(account_id)

        return render_template(
            "dashboard.html",
            lang=lang,
            t=translations,
            lang_names=LANG_NAMES,
            account=account,
            family_members=family_members,
            history=history,
            saved_schemes=saved_schemes,
            error=str(exc)
        )


@app.route(
    "/dashboard/submission/<int:submission_id>"
)
@login_required
def dashboard_view_submission(submission_id):

    lang = get_lang()
    account_id = current_account_id()

    translations = TRANSLATIONS.get(lang, TRANSLATIONS["en"])

    submission = dashboard_service.get_submission(submission_id, account_id)

    if submission is None:
        return redirect(url_for("dashboard"))

    profile = submission["profile"]
    results = submission["results"]

    accessible = results.get("accessible", [])
    blocked = results.get("blocked", [])
    not_fit = results.get("not_fit", [])
    eligibility_percentage = results.get("eligibility_percentage")

    saved_scheme_names = dashboard_service.get_saved_scheme_names(account_id)

    print_mode = request.args.get("print") == "1"

    return render_template(

        "results.html",

        name=profile.get("name"),
        age=profile.get("age"),
        state=profile.get("state"),
        occupation=profile.get("occupation"),
        income=profile.get("annual_income"),
        gender=profile.get("gender"),
        category=profile.get("category"),
        disability=profile.get("disability"),
        documents=profile.get("documents_owned", []),

        benefits=accessible,
        accessible=accessible,
        blocked=blocked,
        not_fit=not_fit,

        next_best_action=None,
        eligibility_percentage=eligibility_percentage,
        ai_explanation="",

        lang=lang,
        t=translations,
        lang_names=LANG_NAMES,

        in_dashboard=True,
        submission_id=submission_id,
        saved_scheme_names=saved_scheme_names,
        print_mode=print_mode
    )


@app.route(
    "/dashboard/family/add",
    methods=["POST"]
)
@login_required
def dashboard_family_add():

    account_id = current_account_id()

    name = request.form.get("name", "")
    relation = request.form.get("relation", "")
    age = request.form.get("age", "")
    gender = request.form.get("gender", "")

    try:
        age_value = int(age) if age.strip() else None
    except ValueError:
        age_value = None

    try:
        dashboard_service.add_family_member(account_id, name, relation, age_value, gender)
    except ValueError:
        pass

    return redirect(url_for("dashboard"))


@app.route(
    "/dashboard/family/delete/<int:member_id>",
    methods=["POST"]
)
@login_required
def dashboard_family_delete(member_id):

    account_id = current_account_id()

    dashboard_service.delete_family_member(member_id, account_id)

    return redirect(url_for("dashboard"))


@app.route(
    "/dashboard/schemes/save",
    methods=["POST"]
)
@login_required
def dashboard_schemes_save():

    account_id = current_account_id()
    scheme_name = request.form.get("scheme_name", "")

    dashboard_service.save_scheme(account_id, scheme_name)

    redirect_to = request.form.get("redirect_to") or url_for("dashboard")

    return redirect(redirect_to)


@app.route(
    "/dashboard/schemes/unsave",
    methods=["POST"]
)
@login_required
def dashboard_schemes_unsave():

    account_id = current_account_id()
    scheme_name = request.form.get("scheme_name", "")

    dashboard_service.unsave_scheme(account_id, scheme_name)

    redirect_to = request.form.get("redirect_to") or url_for("dashboard")

    return redirect(redirect_to)


@app.route(
    "/dashboard/profile/update",
    methods=["POST"]
)
@login_required
def dashboard_profile_update():

    account_id = current_account_id()

    full_name = request.form.get("full_name", "")
    contact = request.form.get("contact", "")

    lang = get_lang()
    translations = TRANSLATIONS.get(lang, TRANSLATIONS["en"])

    try:

        auth_service.update_account_profile(account_id, full_name, contact)

        return redirect(url_for("dashboard"))

    except auth_service.AccountError as exc:

        account = auth_service.get_account(account_id)
        family_members = dashboard_service.get_family_members(account_id)
        history = dashboard_service.get_submissions_for_account(account_id)
        saved_schemes = dashboard_service.get_saved_schemes(account_id)

        return render_template(
            "dashboard.html",
            lang=lang,
            t=translations,
            lang_names=LANG_NAMES,
            account=account,
            family_members=family_members,
            history=history,
            saved_schemes=saved_schemes,
            error=str(exc)
        )


# =========================================================
# HOME
# =========================================================

@app.route(
    "/",
    methods=["GET", "POST"]
)
def home():

    lang = get_lang()


    translations = TRANSLATIONS.get(
        lang,
        TRANSLATIONS["en"]
    )


    # =====================================================
    # GET
    # =====================================================

    if request.method == "GET":

        return render_template(

            "index.html",

            lang=lang,

            t=translations,

            lang_names=LANG_NAMES,

            error=None
        )


    # =====================================================
    # POST
    # =====================================================

    try:

        # -------------------------------------------------
        # BUILD USER
        # -------------------------------------------------

        user = build_user_from_form()


        # -------------------------------------------------
        # SAVE USER
        # -------------------------------------------------

        user = save_user_to_database(
            user
        )


        # -------------------------------------------------
        # RECOMMENDATIONS
        # -------------------------------------------------

        result = generate_recommendations(
            user
        )


        accessible = result.get(
            "accessible",
            []
        )


        blocked = result.get(
            "blocked",
            []
        )


        not_fit = result.get(
            "not_fit",
            []
        )


        # -------------------------------------------------
        # NEXT BEST ACTION
        # -------------------------------------------------

        next_best_action = (
            compute_next_best_action(
                blocked,
                lang
            )
        )


        # -------------------------------------------------
        # DASHBOARD EXTRAS: eligibility % and document checklists
        # -------------------------------------------------

        eligibility_percentage = compute_eligibility_percentage(
            accessible,
            blocked
        )

        blocked = compute_document_checklists(
            blocked,
            user.get("documents_owned", [])
        )


        # -------------------------------------------------
        # AI EXPLANATION
        # -------------------------------------------------

        explanation = (
            generate_ai_explanation(
                user,
                result,
                lang
            )
        )


        # -------------------------------------------------
        # RESULT PAGE
        # -------------------------------------------------

        return render_template(

            "results.html",

            name=user["name"],

            age=user["age"],

            state=user["state"],

            occupation=user["occupation"],

            income=user["annual_income"],

            gender=user["gender"],

            category=user["category"],

            disability=user["disability"],

            documents=user["documents_owned"],

            benefits=accessible,

            accessible=accessible,

            blocked=blocked,

            not_fit=not_fit,

            next_best_action=next_best_action,

            eligibility_percentage=eligibility_percentage,

            ai_explanation=explanation,

            lang=lang,

            t=translations,

            lang_names=LANG_NAMES
        )


    except Exception as exc:

        traceback.print_exc()


        return render_template(

            "index.html",

            lang=lang,

            t=translations,

            lang_names=LANG_NAMES,

            error=str(exc)
        )


# =========================================================
# SCHEMES API
# =========================================================

@app.route(
    "/api/schemes",
    methods=["GET"]
)
def schemes_api():

    try:

        schemes = _safe_call(
            get_all_schemes
        ) or []


        return jsonify({

            "schemes":
                schemes
        })


    except Exception as exc:

        traceback.print_exc()


        return jsonify({

            "error":
                str(exc)

        }), 500


# =========================================================
# RECOMMENDATION API
# =========================================================

@app.route(
    "/api/recommend",
    methods=["POST"]
)
def recommend_api():

    try:

        data = (
            request.get_json(
                silent=True
            ) or {}
        )


        required = [

            "name",

            "age",

            "state",

            "annual_income"
        ]


        missing = [

            field

            for field in required

            if data.get(field) in (
                None,
                ""
            )
        ]


        if missing:

            return jsonify({

                "error":
                    "Missing required fields: "
                    + ", ".join(missing)

            }), 400


        # -------------------------------------------------
        # AGE
        # -------------------------------------------------

        try:

            age_value = int(
                data.get("age")
            )

        except (
            ValueError,
            TypeError
        ):

            return jsonify({

                "error":
                    "Age must be a valid number."

            }), 400


        # -------------------------------------------------
        # INCOME
        # -------------------------------------------------

        try:

            income_value = float(
                data.get("annual_income")
            )

        except (
            ValueError,
            TypeError
        ):

            return jsonify({

                "error":
                    "Annual income must be a valid number."

            }), 400


        # -------------------------------------------------
        # DISABILITY
        # -------------------------------------------------

        try:

            disability_value = int(
                data.get(
                    "disability",
                    0
                )
            )

        except (
            ValueError,
            TypeError
        ):

            disability_value = 0


        # -------------------------------------------------
        # USER
        # -------------------------------------------------

        user = {

            "name":
                data.get("name"),

            "age":
                age_value,

            "gender":
                data.get(
                    "gender",
                    "ALL"
                ),

            "state":
                data.get(
                    "state",
                    ""
                ),

            "annual_income":
                income_value,

            "category":
                data.get(
                    "category",
                    "ALL"
                ),

            "occupation":
                data.get(
                    "occupation",
                    ""
                ),

            "disability":
                disability_value,

            "documents_owned":
                data.get(
                    "documents_owned",
                    []
                )
        }


        # -------------------------------------------------
        # SAVE
        # -------------------------------------------------

        user = save_user_to_database(
            user
        )


        # -------------------------------------------------
        # RECOMMENDATIONS
        # -------------------------------------------------

        result = generate_recommendations(
            user
        )


        accessible = result.get(
            "accessible",
            []
        )


        blocked = result.get(
            "blocked",
            []
        )


        not_fit = result.get(
            "not_fit",
            []
        )


        # -------------------------------------------------
        # LANGUAGE
        # -------------------------------------------------

        lang = get_lang()


        # -------------------------------------------------
        # NEXT ACTION
        # -------------------------------------------------

        next_best_action = (
            compute_next_best_action(
                blocked,
                lang
            )
        )


        # -------------------------------------------------
        # DASHBOARD EXTRAS: eligibility % and document checklists
        # -------------------------------------------------

        eligibility_percentage = compute_eligibility_percentage(
            accessible,
            blocked
        )

        blocked = compute_document_checklists(
            blocked,
            user.get("documents_owned", [])
        )


        # -------------------------------------------------
        # AI
        # -------------------------------------------------

        explanation = (
            generate_ai_explanation(
                user,
                result,
                lang
            )
        )


        return jsonify({

            "user_id":
                user["id"],

            "results": {

                "accessible":
                    accessible,

                "blocked":
                    blocked,

                "not_fit":
                    not_fit
            },

            "eligibility_percentage":
                eligibility_percentage,

            "next_best_action":
                next_best_action,

            "ai_explanation":
                explanation
        })


    except Exception as exc:

        traceback.print_exc()


        return jsonify({

            "error":
                str(exc)

        }), 500


# =========================================================
# ERROR HANDLERS
# =========================================================

@app.errorhandler(404)
def page_not_found(error):

    lang = session.get(
        "lang",
        "en"
    )


    return render_template(

        "index.html",

        lang=lang,

        t=TRANSLATIONS.get(
            lang,
            TRANSLATIONS["en"]
        ),

        lang_names=LANG_NAMES,

        error="Page not found."

    ), 404


@app.errorhandler(500)
def internal_server_error(error):

    traceback.print_exc()


    lang = session.get(
        "lang",
        "en"
    )


    return render_template(

        "index.html",

        lang=lang,

        t=TRANSLATIONS.get(
            lang,
            TRANSLATIONS["en"]
        ),

        lang_names=LANG_NAMES,

        error="Internal server error."

    ), 500


# =========================================================
# DATABASE INITIALIZATION
# =========================================================

def initialize_database():

    try:

        init_db()

        create_tables()

        seed_schemes()

        print(
            "Database initialized successfully."
        )

    except Exception:

        print(
            "Database initialization failed."
        )

        traceback.print_exc()


# =========================================================
# RUN
# =========================================================

if __name__ == "__main__":

    initialize_database()

    # host="0.0.0.0" makes Flask listen on every network interface on this
    # machine, not just localhost - so phones/tablets/other laptops on the
    # SAME WiFi network can reach it at http://<your-computer's-LAN-IP>:5000
    # instead of only http://127.0.0.1:5000 working on this machine alone.
    app.run(

        debug=True,

        host="0.0.0.0",

        port=5000
    )