# ഓൺലൈൻ അപേക്ഷ (സാമ്പിൾ)

## കമ്പ്യൂട്ടറിൽ പ്രവർത്തിപ്പിക്കാൻ
1. python.org-ൽ നിന്ന് Python ഇൻസ്റ്റാൾ ചെയ്യുക (Windows-ൽ "Add Python to PATH" ടിക്ക് ചെയ്യുക).
2. ഈ ഫോൾഡറിൽ ടെർമിനൽ / Command Prompt തുറന്ന്:

       pip install -r requirements.txt
       python app.py

3. ബ്രൗസറിൽ http://localhost:5000 തുറക്കുക. അഡ്മിൻ: http://localhost:5000/admin

അഡ്മിൻ യൂസർനെയിം `admin`. പാസ്‌വേഡ് ആദ്യ തവണ തനിയെ ഉണ്ടാകും: `data/admin-password.txt` നോക്കുക.
ലോഗിൻ ചെയ്ത് പാസ്‌വേഡ് മാറ്റിയാൽ ആ ഫയൽ തനിയെ ഇല്ലാതാകും.

## മാറ്റങ്ങൾ
- സൈറ്റിന്റെ പേര്, അപേക്ഷാ തരങ്ങൾ: `app.py`-യുടെ മുകളിൽ `SITE_NAME`, `TYPES`
- ആപ്പിന്റെ പേര്: `static/manifest.json`
- നിറങ്ങൾ: `static/style.css`-ലെ `:root` വരി

## ഇന്റർനെറ്റിൽ ഇടാൻ
Python (WSGI) പിന്തുണയ്ക്കുന്ന ഹോസ്റ്റിംഗ് വേണം. WSGI ഫയലിൽ `from app import app as application` എന്ന് നൽകുക.
HTTPS ഉള്ള സെർവറിൽ environment variable `HTTPS=1` നൽകുക.
`data` ഫോൾഡറിലാണ് എല്ലാ അപേക്ഷകളും. അത് പതിവായി ബാക്കപ്പ് ചെയ്യുക, പരസ്യമാക്കരുത്.

## മൊബൈൽ ആപ്പ്
HTTPS വിലാസത്തിൽ സൈറ്റ് ഇട്ടശേഷം ഫോണിലെ Chrome-ൽ തുറന്ന് മെനുവിൽ "Add to Home screen" / "Install app" അമർത്തുക.
