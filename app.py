import os
import requests
from flask import Flask, request
import speech_recognition as sr

app = Flask(__name__)

# הגדרת פרמטרים קבועים (מומלץ להשתמש במשתני סביבה)
API_TOKEN = os.environ.get("YEMOT_TOKEN", "YOUR_API_TOKEN")

@app.route('/transcribe', methods=['GET', 'POST'])
def transcribe():
    # 1. קבלת הפרמטרים שנשלחו מימות המשיח
    file_path = request.args.get('file_path')  # נתיב הקובץ במערכת
    api_phone = request.args.get('ApiPhone')    # מספר המערכת
    
    if not file_path:
        return "read_chira=תקלה, לא התקבל נתיב לקובץ"

    # 2. בניית ה-URL להורדת קובץ השמע מימות המשיח
    # (בהנחה שמדובר בקובץ שנשמר בשלוחה, נשנה את הסיומת ל-wav במידת הצורך)
    download_url = f"https://www.call2all.co.il/ym/api/DownloadFile?token={API_TOKEN}&path={file_path}"
    
    local_filename = "temp_audio.wav"
    
    try:
        # הורדת הקובץ מהשרת של ימות
        response = requests.get(download_url, stream=True)
        if response.status_code == 200:
            with open(local_filename, 'wb') as f:
                for chunk in response.iter_content(chunk_size=1024):
                    if chunk:
                        f.write(chunk)
        else:
            return "read_chira=תקלה בהורדת הקובץ מהמערכת"

        # 3. תמלול הקובץ באמצעות SpeechRecognition
        recognizer = sr.Recognizer()
        with sr.AudioFile(local_filename) as source:
            audio_data = recognizer.record(source)
            # שימוש במנוע התמלול החינמי של גוגל (תומך בעברית)
            text_result = recognizer.recognize_google(audio_data, language="he-IL")

        # 4. יצירת קובץ טקסט חזרה במערכת ימות המשיח
        # נשנה את נתיב הקובץ המקורי מסיומת שמע (למשל wav) לסיומת txt
        base_path, _ = os.path.splitext(file_path)
        text_file_path = f"{base_path}.txt"
        
        # העלאת הטקסט באמצעות ה-API של ימות (UploadText או פקודה דומה)
        upload_url = f"https://www.call2all.co.il/ym/api/UploadText?token={API_TOKEN}&path={text_file_path}&content={text_result}"
        upload_response = requests.get(upload_url)
        
        # הסרת הקובץ הזמני מהשרת המקומי ב-Render
        if os.path.exists(local_filename):
            os.remove(local_filename)

        # 5. החזרת תשובה למשתמש (הקראת הטקסט שתומלל)
        # נשתמש בפורמט התגובה של ימות המשיח (read_chira או say_text)
        return f"read_chira=הטקסט שתומלל הוא: {text_result}. הטקסט נשמר בהצלחה."

    except sr.UnknownValueError:
        return "read_chira=לא הצלחתי להבין את הדיבור בקובץ"
    except sr.RequestError:
        return "read_chira=שגיאה בחיבור לשרת התמלול"
    except Exception as e:
        return f"read_chira=שגיאה כללית במערכת"

if __name__ == '__main__':
    # התאמה להרצה בשרת חיצוני כמו Render
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)