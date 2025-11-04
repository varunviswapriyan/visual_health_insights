
import os
os.environ['TF_ENABLE_ONEDNN_OPTS'] = '0'  # Suppress TensorFlow warnings


try:
   from transformers import pipeline, ai_AutoTokenizer, AutoModelForCausalLM
   import torch
   TRANSFORMERS_AVAILABLE = True
except ImportError:
   TRANSFORMERS_AVAILABLE = False
   print("⚠️ Transformers not available. Install with: pip install transformers torch")




class AIRiskSummarizer:
   """AI-powered health risk summarizer using local models"""
  
   def __init__(self):
       """Initialize AI model"""
       self.model_loaded = False
       self.generator = None
      
       if TRANSFORMERS_AVAILABLE:
           try:
               print("🤖 Loading AI model... (this may take a minute first time)")
               # Use a small, fast model that works on CPU
               model_name = "distilgpt2"  # Small, fast model
              
               self.tokenizer = AutoTokenizer.from_pretrained(model_name)
               self.model = AutoModelForCausalLM.from_pretrained(model_name)
              
               self.generator = pipeline(
                   "text-generation",
                   model=self.model,
                   tokenizer=self.tokenizer,
                   max_length=200,
                   device=-1  # Use CPU
               )
              
               self.model_loaded = True
               print("✅ AI model loaded successfully!")
              
           except Exception as e:
               print(f"⚠️ Could not load AI model: {e}")
               self.model_loaded = False
  
   def generate_patient_summary(self, patient_name: str, age: int, gender: str, risks: dict) -> str:
       """Generate AI-powered personalized health summary"""
      
       if not self.model_loaded:
           return self._generate_rule_based_summary(patient_name, age, gender, risks)
      
       # Create prompt for AI
       prompt = self._create_summary_prompt(patient_name, age, gender, risks)
      
       try:
           # Generate with AI
           result = self.generator(
               prompt,
               max_length=150,
               num_return_sequences=1,
               temperature=0.7,
               do_sample=True,
               pad_token_id=self.tokenizer.eos_token_id
           )
          
           ai_text = result[0]['generated_text']
          
           # Clean up the output
           summary = ai_text.replace(prompt, "").strip()
          
           # If AI output is too short or weird, fall back to rule-based
           if len(summary) < 50:
               return self._generate_rule_based_summary(patient_name, age, gender, risks)
          
           return summary
          
       except Exception as e:
           print(f"AI generation failed: {e}")
           return self._generate_rule_based_summary(patient_name, age, gender, risks)
  
   def _create_summary_prompt(self, patient_name: str, age: int, gender: str, risks: dict) -> str:
       """Create prompt for AI model"""
      
       risk_level = risks.get("risk_level", "Unknown")
       overall_score = risks.get("overall_score", 0)
      
       # Get top 3 risk categories
       top_risks = []
       for category, data in risks.items():
           if isinstance(data, dict) and "risk_level" in data:
               if data["risk_level"] in ["High", "Moderate"]:
                   top_risks.append(category.replace("_", " ").title())
      
       top_risks_str = ", ".join(top_risks[:3]) if top_risks else "no significant risks"
      
       prompt = f"""Health Summary for {patient_name}, {age} year old {gender}.


Overall Risk: {risk_level} (Score: {overall_score:.0f}/100)
Main concerns: {top_risks_str}


Professional medical summary:"""
      
       return prompt
  
   def _generate_rule_based_summary(self, patient_name: str, age: int, gender: str, risks: dict) -> str:
       """Fallback: Generate summary without AI"""
      
       risk_level = risks.get("risk_level", "Unknown")
       overall_score = risks.get("overall_score", 0)
      
       # Collect high and moderate risks
       concerns = []
       for category, data in risks.items():
           if isinstance(data, dict) and "risk_level" in data:
               if data["risk_level"] == "High":
                   concerns.append(f"**{category.replace('_', ' ').title()}** (High Risk)")
               elif data["risk_level"] == "Moderate":
                   concerns.append(f"**{category.replace('_', ' ').title()}** (Moderate Risk)")
      
       # Build summary
       if overall_score > 60:
           summary = f"""**{patient_name}**, a {age}-year-old {gender}, shows a **High Risk** profile with an overall risk score of **{overall_score:.0f}/100**.


**Primary Concerns:**
{chr(10).join(f"• {c}" for c in concerns) if concerns else "• Multiple risk factors detected"}


**Immediate Actions Recommended:**
• Schedule comprehensive medical evaluation
• Review all current medications with healthcare provider
• Implement aggressive lifestyle modifications
• Begin more frequent health monitoring


This risk profile suggests potential health complications could develop within the next 2-5 years without intervention. Early action is critical."""


       elif overall_score > 30:
           summary = f"""**{patient_name}**, a {age}-year-old {gender}, presents a **Moderate Risk** profile with an overall risk score of **{overall_score:.0f}/100**.


**Areas of Concern:**
{chr(10).join(f"• {c}" for c in concerns) if concerns else "• Some health factors need attention"}


**Recommended Actions:**
• Schedule follow-up with primary care physician
• Implement preventive lifestyle changes
• Monitor key health metrics regularly
• Consider specialist consultation for high-risk areas


With proactive management, most identified risks can be significantly reduced over the next 1-3 years."""


       elif overall_score > 10:
           summary = f"""**{patient_name}**, a {age}-year-old {gender}, demonstrates a **Low Risk** profile with an overall risk score of **{overall_score:.0f}/100**.


**Minor Considerations:**
{chr(10).join(f"• {c}" for c in concerns) if concerns else "• Few health concerns identified"}


**Recommendations:**
• Continue regular health screenings
• Maintain current healthy habits
• Address minor concerns through lifestyle optimization
• Annual check-ups recommended


Overall health trajectory is positive. Continue current practices."""


       else:
           summary = f"""**{patient_name}**, a {age}-year-old {gender}, shows a **Minimal Risk** profile with an excellent overall risk score of **{overall_score:.0f}/100**.


**Health Status:**
• No significant risk factors detected
• Lab values within normal ranges
• Current health practices appear effective


**Recommendations:**
• Continue healthy lifestyle
• Maintain regular screening schedule
• Stay informed about age-appropriate health concerns


Excellent health profile. Keep up the great work!"""
      
       return summary
  
   def generate_risk_explanation(self, risk_category: str, risk_data: dict) -> str:
       """Generate AI explanation for a specific risk category"""
      
       if not self.model_loaded:
           return self._generate_rule_based_explanation(risk_category, risk_data)
      
       risk_level = risk_data.get("risk_level", "Unknown")
       risk_score = risk_data.get("risk_score", 0)
       factors = risk_data.get("risk_factors", [])
      
       prompt = f"""{risk_category} Risk Assessment:
Risk Level: {risk_level} ({risk_score}/100)
Key factors: {', '.join(factors[:2])}


What this means for the patient:"""
      
       try:
           result = self.generator(
               prompt,
               max_length=100,
               num_return_sequences=1,
               temperature=0.7,
               pad_token_id=self.tokenizer.eos_token_id
           )
          
           explanation = result[0]['generated_text'].replace(prompt, "").strip()
          
           if len(explanation) < 30:
               return self._generate_rule_based_explanation(risk_category, risk_data)
          
           return explanation
          
       except:
           return self._generate_rule_based_explanation(risk_category, risk_data)
  
   def _generate_rule_based_explanation(self, risk_category: str, risk_data: dict) -> str:
       """Generate explanation without AI"""
      
       risk_level = risk_data.get("risk_level", "Unknown")
       risk_score = risk_data.get("risk_score", 0)
      
       if risk_level == "High":
           return f"This {risk_category} assessment indicates significant health concerns that require immediate attention. With a score of {risk_score}/100, there is substantial risk of developing complications without intervention."
       elif risk_level == "Moderate":
           return f"The {risk_category} evaluation shows moderate concerns that should be addressed proactively. At {risk_score}/100, lifestyle changes and medical monitoring can significantly reduce future complications."
       else:
           return f"Your {risk_category} profile appears favorable with a score of {risk_score}/100. Continue current health practices and maintain regular monitoring."
  
   def generate_medication_advice(self, medication_name: str, risk_info: str) -> str:
       """Generate personalized medication advice"""
      
       # Rule-based medication advice (works without AI)
       advice_map = {
           "ibuprofen": "While effective for pain relief, long-term ibuprofen use can affect your kidneys and stomach. Consider using it only when needed, not daily. Ask your doctor about alternatives like acetaminophen for chronic pain.",
          
           "atorvastatin": "Atorvastatin helps lower cholesterol effectively. Take it consistently at the same time daily for best results. Report any unusual muscle pain immediately, as this can be a side effect.",
          
           "lisinopril": "This blood pressure medication protects your heart and kidneys. Take it exactly as prescribed. Notify your doctor if you develop a persistent dry cough, as this is a known side effect.",
          
           "omeprazole": "Omeprazole reduces stomach acid effectively. For best results, take it 30 minutes before breakfast. Long-term use may affect calcium absorption, so consider calcium supplements.",
          
           "vitamin d supplement": "Vitamin D supports bone health and immune function. Take with a meal containing fat for better absorption. Your current supplementation appears appropriate.",
       }
      
       med_lower = medication_name.lower()
      
       for key, advice in advice_map.items():
           if key in med_lower:
               return advice
      
       return f"Continue taking {medication_name} as prescribed by your healthcare provider. Attend regular follow-ups to monitor effectiveness and side effects."
