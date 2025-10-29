from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename
from app import TranscriptionEngine
import os

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = 'uploads'
TRANSCRIPTION_FOLDER = 'transcriptions'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(TRANSCRIPTION_FOLDER, exist_ok=True)

@app.route('/transcribe', methods=['POST'])
def transcribe_audio():
    if 'file' not in request.files:
        return jsonify({"error": "No file part"}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({"error": "No selected file"}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)

    model_size = request.form.get('model', 'small')
    language = request.form.get('language', 'pt')
    min_silence_duration = float(request.form.get('min_silence_duration', 0.5))
    generate_silences = request.form.get('generate_silences', 'true').lower() == 'true'
    include_words = request.form.get('include_words', 'true').lower() == 'true'

    engine = TranscriptionEngine(
        model_size=model_size,
        language=language if language != 'auto' else None,
        min_silence_duration=min_silence_duration
    )

    try:
        result = engine.transcribe(
            filepath,
            output_dir=TRANSCRIPTION_FOLDER,
            generate_silences=generate_silences,
            include_words=include_words
        )

        base_filename = os.path.splitext(filename)[0]
        download_links = {
            "json": f"/download/{base_filename}_transcription.json",
            "srt": f"/download/{base_filename}.srt"
        }
        if generate_silences:
            download_links["silences"] = f"/download/{base_filename}_silences.json"

        result['download_links'] = download_links

        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        if os.path.exists(filepath):
            os.remove(filepath)

@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory(TRANSCRIPTION_FOLDER, filename, as_attachment=True)

if __name__ == '__main__':
    app.run(debug=True)
