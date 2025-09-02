from flask import Flask, request, jsonify
from flask_cors import CORS
import mysql.connector
from transformers import pipeline
import json

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# MySQL configuration
db_config = {
    'host': 'localhost',
    'user': 'your_username',
    'password': 'your_password',
    'database': 'mood_journal'
}

# Initialize sentiment analysis pipeline
sentiment_analyzer = pipeline("sentiment-analysis")

@app.route('/analyze', methods=['POST'])
def analyze_sentiment():
    data = request.json
    journal_text = data.get('text', '')
    
    if not journal_text:
        return jsonify({'error': 'No text provided'}), 400
    
    # Analyze sentiment using Hugging Face pipeline
    result = sentiment_analyzer(journal_text)[0]
    
    # Store entry in database
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()
        
        query = "INSERT INTO journal_entries (entry_text, sentiment_label, sentiment_score) VALUES (%s, %s, %s)"
        cursor.execute(query, (journal_text, result['label'], result['score']))
        conn.commit()
        
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({'error': 'Failed to save entry'}), 500
    
    return jsonify({
        'sentiment': result['label'],
        'score': result['score']
    })

@app.route('/entries', methods=['GET'])
def get_entries():
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)
        
        query = "SELECT * FROM journal_entries ORDER BY created_at DESC LIMIT 10"
        cursor.execute(query)
        entries = cursor.fetchall()
        
        cursor.close()
        conn.close()
        
        return jsonify(entries)
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({'error': 'Failed to fetch entries'}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)

    # MySQL configuration - Update these values for your setup
db_config = {
    'host': 'localhost',      # Change if your MySQL is on a different server
    'user': 'root',           # Your MySQL username
    'password': 'password',   # Your MySQL password
    'database': 'mood_journal'
}
# app.py
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
import mysql.connector
import requests
import os
from datetime import datetime

app = Flask(__name__)
CORS(app)

# MySQL configuration - Update these values for your setup
db_config = {
    'host': 'localhost',
    'user': 'root',           # Change to your MySQL username
    'password': 'password',   # Change to your MySQL password
    'database': 'mood_journal'
}

# Hugging Face API configuration
HF_API_URL = "https://api-inference.huggingface.co/models/j-hartmann/emotion-english-distilroberta-base"
HF_API_TOKEN = os.environ.get("hf_vaEeBAlNiNAJQgkaNmahkhmqfsAZEYPbh")  # Replace with your actual token

headers = {"Authorization": f"Bearer {HF_API_TOKEN}"}

def query_huggingface(payload):
    """Send text to Hugging Face API for sentiment analysis"""
    response = requests.post(HF_API_URL, headers=headers, json=payload)
    return response.json()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze_sentiment():
    data = request.json
    journal_text = data.get('text', '')
    
    if not journal_text:
        return jsonify({'error': 'No text provided'}), 400
    
    # Analyze sentiment using Hugging Face API
    try:
        hf_response = query_huggingface({"inputs": journal_text})
        
        if isinstance(hf_response, list) and len(hf_response) > 0:
            # Get the emotion with the highest score
            emotions = hf_response[0]
            top_emotion = max(emotions, key=lambda x: x['score'])
            sentiment_label = top_emotion['label']
            sentiment_score = top_emotion['score']
        else:
            return jsonify({'error': 'Invalid response from sentiment analysis'}), 500
            
    except Exception as e:
        print(f"Hugging Face API error: {e}")
        return jsonify({'error': 'Failed to analyze sentiment'}), 500
    
    # Store entry in database
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor()
        
        query = "INSERT INTO journal_entries (entry_text, sentiment_label, sentiment_score) VALUES (%s, %s, %s)"
        cursor.execute(query, (journal_text, sentiment_label, sentiment_score))
        conn.commit()
        
        entry_id = cursor.lastrowid
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({'error': 'Failed to save entry'}), 500
    
    return jsonify({
        'id': entry_id,
        'sentiment': sentiment_label,
        'score': sentiment_score
    })

@app.route('/entries', methods=['GET'])
def get_entries():
    try:
        conn = mysql.connector.connect(**db_config)
        cursor = conn.cursor(dictionary=True)
        
        query = "SELECT * FROM journal_entries ORDER BY created_at DESC LIMIT 10"
        cursor.execute(query)
        entries = cursor.fetchall()
        
        # Convert datetime objects to strings for JSON serialization
        for entry in entries:
            if isinstance(entry['created_at'], datetime):
                entry['created_at'] = entry['created_at'].isoformat()
        
        cursor.close()
        conn.close()
        
        return jsonify(entries)
    except Exception as e:
        print(f"Database error: {e}")
        return jsonify({'error': 'Failed to fetch entries'}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)