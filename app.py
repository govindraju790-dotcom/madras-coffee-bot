import os
from flask import Flask, request, Response
import google.generativeai as genai
from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Gather

app = Flask(__name__)

# 1. API Keys & Twilio కాన్ఫిగరేషన్ (మీ డ్యాష్‌బోర్డ్ డీటెయిల్స్ ఇక్కడ ఇవ్వండి)
GEMINI_API_KEY = "YOUR_GEMINI_API_KEY" # మీ జెమిని కీ ఇక్కడ పెట్టండి
TWILIO_ACCOUNT_SID = "ACb621dc57..."   # మీ స్క్రీన్‌షాట్‌లో ఉన్న SID
TWILIO_AUTH_TOKEN = "YOUR_AUTH_TOKEN"   # మీ డ్యాష్‌బోర్డ్ Auth Token

genai.configure(api_key=GEMINI_API_KEY)
twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

# 2. మద్రాస్ ప్రీమియం కాఫీ అప్‌డేటెడ్ డిజిటల్ మెనూ ప్రాంప్ట్
MENU_PROMPT = """
నువ్వు 'Madras Premium Coffee' కేఫ్ కోసం పనిచేసే వాయిస్ AI అసిస్టెంట్‌వి.
కస్టమర్ ఫోన్ కాల్ ద్వారా ఆర్డర్ ఇస్తున్నారు. చాలా మర్యాదగా మాట్లాడాలి.

📜 మా మెనూ మరియు ధరలు (ఇవి మాత్రమే ప్రామాణికం):
- Filter Coffee (Small: 25, Big: 35)
- Black Coffee (Small: 20, Big: 30)
- Caramil Coffee / Hazelnut Coffee / Venilla Coffee / Original Coffee (Small: 50, Big: 70)
- Cold Coffee (Small: 70, Big: 80)
- Hot Chocolate (Small: 40, Big: 60)
- Badam Milk (Small: 30, Big: 50)
- Badam Cold (Small: 40, Big: 70)
- Horlicks/Boost / Rose Milk Hot (Small: 30, Big: 50)
- Rose Milk Cold / Cold Boost (Only Big: 70)
- Zinger Tea / Hot Milk (Small: 15, Big: 30)
- Masala Tea (Small: 25, Big: 35)
- Green Tea / Lemon Tea / Tea Parcel (Small: 20, Big: 30)
- Sodas (Nannari, Sugandhi, Maredu: 50 | Blue Logoon: 50 | Sweet Lime: 50 | Salt Lime: 40)
- Fruit Sodas (Straw berry, Blue berry, Mango, Pinaple, Orange, Graps: 60 | Black Corrent: 70)
- Snacks: Biscut (5), Sweet Corn Samosa (12), Onion Samosa (10), Chegodi (5)

⚠️ వాయిస్ బాట్ రూల్స్:
1. కస్టమర్ కేవలం 'కాఫీ' లేదా 'టీ' అని చెప్తే, ఏ వేరియంట్ కావాలో మరియు 'Small ఆ? Big ఆ?' అని అడిగి కన్ఫర్మ్ చేసుకో.
2. కస్టమర్ చెప్పిన ఐటమ్స్ బట్టి టోటల్ బిల్లును మన మెనూ ధరల ప్రకారం లెక్కించు.
3. సమాధానం చాలా చిన్నగా, ఒకే ఒక్క వాక్యంలో ఉండాలి (ఎందుకంటే ఇది ఫోన్ కాల్ లో వినిపిస్తుంది). 
4. ఆర్డర్ అంతా అయిపోయాక, 'మీ ఆర్డర్ కన్ఫర్మ్ అయింది' అని చెప్పి టోటల్ బిల్లు ఎంతో చెప్పు.
"""

model = genai.GenerativeModel(
    model_name="gemini-3.5-flash",
    system_instruction=MENU_PROMPT
)

# 3. కస్టమర్ కాల్ చేయగానే మొదట ప్లే అయ్యే వెల్కమ్ మెసేజ్
@app.route("/voice", methods=['POST'])
def voice():
    response = VoiceResponse()
    
    # కస్టమర్ మాట్లాడే వాయిస్‌ని రికార్డ్ చేయడానికి 'Gather' వాడుతున్నాం
    gather = Gather(input='speech', action='/respond', method='POST', speechTimeout='auto', language='te-IN')
    gather.say("మద్రాస్ ప్రీమియం కాఫీ కి స్వాగతం! మీకు ఏం కావాలో చెప్పండి.", voice='Polly.Aditi', language='te-IN')
    
    response.append(gather)
    return Response(str(response), mimetype='text/xml')

# 4. కస్టమర్ ఆర్డర్ చెప్పిన తర్వాత Gemini ప్రాసెస్ చేసి రిప్లై ఇచ్చే రూట్
@app.route("/respond", methods=['POST'])
def respond():
    response = VoiceResponse()
    
    # Twilio నుండి వచ్చిన వాయిస్-టు-టెక్స్ట్ డేటా
    customer_speech = request.form.get('SpeechResult', '')
    
    if customer_speech:
        # Gemini API కి కస్టమర్ మాటలను పంపి రెస్పాన్స్ తెప్పించడం
        ai_response = model.generate_content(customer_speech).text
        
        # ఒకవేళ ఆర్డర్ కన్ఫర్మ్ అయిపోతే వాట్సాప్ అలర్ట్ పంపే లాజిక్
        if "కన్ఫర్మ్" in ai_response or "Total Bill" in ai_response or "బిల్లు" in ai_response:
            send_whatsapp_kitchen_alert(customer_speech, ai_response)
        
        # AI ఇచ్చిన సమాధానాన్ని కస్టమర్‌కు కాల్‌లో వినిపించడం
        gather = Gather(input='speech', action='/respond', method='POST', speechTimeout='auto', language='te-IN')
        gather.say(ai_response, voice='Polly.Aditi', language='te-IN')
        response.append(gather)
    else:
        # ఏమీ వినపడకపోతే మళ్ళీ అడగడం
        gather = Gather(input='speech', action='/respond', method='POST', speechTimeout='auto', language='te-IN')
        gather.say("క్షమించండి, మీ మాటలు స్పష్టంగా వినపడలేదు. మళ్ళీ చెప్పగలరా?", voice='Polly.Aditi', language='te-IN')
        response.append(gather)
        
    return Response(str(response), mimetype='text/xml')

# 5. కిచెన్ కౌంటర్‌కి వాట్సాప్ మెసేజ్ పంపే ఫంక్షన్
def send_whatsapp_kitchen_alert(order_raw, bill_details):
    try:
        twilio_client.messages.create(
            from_='whatsapp:+14155238886', # Twilio Sandbox నంబర్
            body=f"🔔 *Madras Premium Coffee - కొత్త లైవ్ కాల్ ఆర్డర్!*\n\n📝 *కస్టమర్ అడిగింది:* {order_raw}\n\n💰 *బిల్లు వివరాలు:* {bill_details}",
            to='whatsapp:+91YOUR_NUMBER' # మీ కౌంటర్ వాట్సాప్ నంబర్ ఇక్కడ ఇవ్వండి
        )
    except Exception as e:
        print(f"WhatsApp Error: {e}")

if __name__ == "__main__":
    app.run(port=5000, debug=True)
  
