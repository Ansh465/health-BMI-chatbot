from flask import Flask, render_template, request, redirect, url_for, make_response, session
from fpdf import FPDF
from io import BytesIO
import os
from google import genai
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
# Generate a secret key if one doesn't exist in environment variables
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'health-recommender-super-secret-key-123')

@app.route('/')
def index():
    return render_template('index.html')

from flask import jsonify

@app.route('/assessment', methods=['GET', 'POST'])
def assessment():
    if request.method == 'POST':
        # Check if the request is JSON
        is_json = request.is_json
        data_source = request.json if is_json else request.form

        try:
            session['age'] = int(data_source.get('age'))
            session['weight'] = float(data_source.get('weight'))
            session['height'] = float(data_source.get('height'))
            session['gender'] = data_source.get('gender')
            session['activity'] = data_source.get('activity')
        except (ValueError, TypeError):
            if is_json:
                return jsonify({"error": "Invalid input"}), 400
            return "Invalid input", 400
        
        # Calculate BMI
        height_m = session['height'] / 100
        bmi = session['weight'] / (height_m ** 2)
        session['bmi'] = round(bmi, 1)

        # Simple logic for "underweight", "normal", "overweight"
        if bmi < 18.5:
            session['status'] = "Underweight"
        elif 18.5 <= bmi < 24.9:
            session['status'] = "Normal weight"
        elif 25 <= bmi < 29.9:
            session['status'] = "Overweight"
        else:
            session['status'] = "Obese"

        # Calculate dummy nutritional requirements (simplified)
        session['nutrition'] = {
            'calories': 2000 if session['gender'] == 'female' else 2500,
            'protein': "50-60g",
            'carbs': "250-300g",
            'fats': "70g",
            'water': "3.0 Liters"
        }
        
        # Save session to ensure it persists immediately
        session.modified = True
        
        if is_json:
            return jsonify({
                "bmi": session['bmi'],
                "status": session['status'],
                "nutrition": session['nutrition']
            })
            
        return render_template('assessment.html')

    return render_template('assessment.html')

@app.route('/recommendations')
def recommendations():
    return render_template('recommendations.html')

@app.route('/summary')
def summary():
    return render_template('summary.html')

@app.route('/download_report')
def download_report():
    if 'bmi' not in session:
        return redirect(url_for('index'))
    
    # Create PDF using FPDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    
    # Title
    pdf.set_font("Helvetica", style="B", size=16)
    pdf.cell(0, 10, "Personalized Health Plan", align="C", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(10)
    
    # User Profile
    pdf.set_font("Helvetica", style="B", size=14)
    pdf.cell(0, 10, "Your Profile", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 8, f"BMI: {session.get('bmi', 'N/A')} ({session.get('status', 'N/A')})", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 8, f"Activity Level: {session.get('activity', 'N/A')}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(5)
    
    # Nutrition
    pdf.set_font("Helvetica", style="B", size=14)
    pdf.cell(0, 10, "Daily Nutritional Requirements", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=12)
    
    # Table Header
    pdf.set_fill_color(240, 240, 240)
    pdf.cell(90, 10, "Nutrient", border=1, fill=True)
    pdf.cell(90, 10, "Amount", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")
    
    # Table Rows
    nutrition = session.get('nutrition', {})
    data = [
        ("Calories", f"{nutrition.get('calories', 'N/A')} kcal"),
        ("Protein", f"{nutrition.get('protein', 'N/A')}"),
        ("Carbohydrates", f"{nutrition.get('carbs', 'N/A')}"),
        ("Fats", f"{nutrition.get('fats', 'N/A')}"),
        ("Water", f"{nutrition.get('water', 'N/A')}")
    ]
    
    for nutrient, amount in data:
        pdf.cell(90, 10, nutrient, border=1)
        pdf.cell(90, 10, amount, border=1, new_x="LMARGIN", new_y="NEXT")
        
    pdf.ln(10)
    
    # Food Essentials
    pdf.set_font("Helvetica", style="B", size=14)
    pdf.cell(0, 10, "Food Essentials & Recommendations", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", size=11)
    
    recommendations_list = [
        ("Proteins (Muscle Repair):", "Chicken breast, lentils, eggs, Greek yogurt, tofu, and lean fish."),
        ("Carbohydrates (Energy):", "Oats, sweet potatoes, brown rice, quinoa, and whole-grain foods."),
        ("Healthy Fats (Brain Health):", "Avocados, almonds, walnuts, olive oil, and chia seeds."),
        ("Vitamins & Hydration:", "Spinach, citrus fruits, berries, bell peppers, and at least 3L of water daily.")
    ]
    
    for title, desc in recommendations_list:
        pdf.set_font("Helvetica", style="B", size=11)
        pdf.cell(0, 8, title, new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", size=11)
        pdf.multi_cell(0, 6, desc)
        pdf.ln(3)
    
    pdf.ln(7)
    pdf.set_font("Helvetica", style="I", size=10)
    pdf.cell(0, 10, "Generated by Health Recommender System", align="C")

    # Output to buffer instead of file
    pdf_output = BytesIO(pdf.output())
    
    response = make_response(pdf_output.read())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = 'attachment; filename=Health_Plan_Summary.pdf'
    
    return response

# Configure Gemini API
GENAI_API_KEY = os.getenv('GEMINI_API_KEY')
if GENAI_API_KEY:
    try:
        client = genai.Client(api_key=GENAI_API_KEY)
    except Exception as e:
        client = None
        print(f"Failed to initialize Gemini Client: {e}")
else:
    client = None
    print("WARNING: GEMINI_API_KEY not found in environment variables.")

@app.route('/api/chat', methods=['POST'])
def chat():
    if not client:
        return {"response": "I'm currently offline (API Key missing or invalid). Please check back later!"}, 503

    data = request.json
    user_message = data.get('message', '')
    
    # Construct context from user_data in session
    context_str = "You are a helpful nutrition assistant. The user's profile is:\n"
    if 'bmi' in session:
        context_str += f"- BMI: {session['bmi']} ({session.get('status', 'Unknown')})\n"
        context_str += f"- Activity Level: {session.get('activity', 'Unknown')}\n"
        context_str += f"- Goals: Healthy eating and nutritional balance.\n"
    else:
        context_str += "- User hasn't completed the assessment yet. Encourage them to do so for better advice.\n"
    
    context_str += f"\nUser Question: {user_message}\n"
    context_str += "Please provide a concise, helpful, and encouraging answer. Do not use Markdown styling since our chat window expects plain text."

    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=context_str
        )
        return {"response": response.text}
    except Exception as e:
        print(f"Gemini API Error: {e}")
        return {"response": "I'm having trouble connecting to my brain right now. Please try again."}, 500

if __name__ == '__main__':
    app.run(debug=True, port=5001)

