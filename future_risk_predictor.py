

import pandas as pd
from typing import Dict, List, Tuple




class FutureRiskPredictor:
   """Predicts future health risks based on current patient data"""
  
   def __init__(self, health_db):
       """Initialize with HealthHistoryDB instance"""
       self.db = health_db
  
   def predict_all_risks(self, patient_id: str) -> Dict:
       """Generate comprehensive risk prediction for a patient"""
       patient_info = self.db.get_patient_info(patient_id)
       labs = self.db.get_patient_labs(patient_id)
       meds = self.db.get_patient_medications(patient_id)
      
       age = patient_info.get("general_info", {}).get("age", 0)
       gender = patient_info.get("general_info", {}).get("gender", "").lower()
       bmi = patient_info.get("general_info", {}).get("bmi", 0)
      
       risks = {
           "cardiovascular": self._assess_cardiovascular_risk(labs, age, gender, bmi),
           "diabetes": self._assess_diabetes_risk(labs, age, bmi),
           "kidney": self._assess_kidney_risk(labs, meds),
           "liver": self._assess_liver_risk(labs, meds),
           "thyroid": self._assess_thyroid_risk(labs),
           "medication_related": self._assess_medication_risks(meds),
           "trend_based": self._assess_trend_risks(labs, patient_id),
       }
      
       # Calculate overall risk score (0-100)
       risk_scores = [r["risk_score"] for r in risks.values() if isinstance(r, dict) and "risk_score" in r]
       risks["overall_score"] = sum(risk_scores) / len(risk_scores) if risk_scores else 0
       risks["risk_level"] = self._categorize_risk(risks["overall_score"])
      
       return risks
  
   def _get_latest_test_value(self, labs: pd.DataFrame, test_name: str):
       """Get the most recent value for a test"""
       test_name_lower = test_name.lower()
       test_data = labs[labs["test_name"] == test_name_lower]
       if not test_data.empty:
           return test_data.iloc[0]["value"]  # Already sorted by date descending
       return None
  
   def _get_test_trend(self, labs: pd.DataFrame, test_name: str) -> str:
       """Determine if test values are increasing, decreasing, or stable"""
       test_name_lower = test_name.lower()
       test_data = labs[labs["test_name"] == test_name_lower].sort_values("date")
      
       if len(test_data) < 2:
           return "insufficient_data"
      
       values = test_data["value"].tolist()
       first_val = values[0]
       last_val = values[-1]
      
       change_percent = ((last_val - first_val) / first_val * 100) if first_val != 0 else 0
      
       if change_percent > 5:
           return "increasing"
       elif change_percent < -5:
           return "decreasing"
       else:
           return "stable"
  
   def _assess_cardiovascular_risk(self, labs: pd.DataFrame, age: int, gender: str, bmi: float) -> Dict:
       """Assess cardiovascular disease risk"""
       risk_factors = []
       risk_score = 0
       recommendations = []
      
       # Check LDL cholesterol
       ldl = self._get_latest_test_value(labs, "ldl")
      
       if ldl:
           if ldl > 190:
               risk_factors.append(f"Very high LDL cholesterol ({ldl} mg/dL) - significantly increases heart disease risk")
               risk_score += 35
               recommendations.append("Consult cardiologist - may need medication adjustment")
           elif ldl > 160:
               risk_factors.append(f"High LDL cholesterol ({ldl} mg/dL) - elevated cardiovascular risk")
               risk_score += 25
               recommendations.append("Consider statin therapy and lifestyle modifications")
           elif ldl > 130:
               risk_factors.append(f"Borderline high LDL cholesterol ({ldl} mg/dL)")
               risk_score += 15
               recommendations.append("Focus on diet and exercise to lower cholesterol")
           elif ldl < 100:
               risk_factors.append(f"Optimal LDL cholesterol ({ldl} mg/dL)")
               recommendations.append("Maintain current healthy lifestyle")
      
       # Age factor
       if age > 65:
           risk_factors.append("Age over 65 - increased cardiovascular risk")
           risk_score += 15
       elif age > 55:
           risk_factors.append("Age over 55 - moderately increased risk")
           risk_score += 10
      
       # BMI factor
       if bmi > 30:
           risk_factors.append(f"Obesity (BMI {bmi}) - increases heart disease risk")
           risk_score += 15
           recommendations.append("Weight loss recommended - consult nutritionist")
       elif bmi > 25:
           risk_factors.append(f"Overweight (BMI {bmi}) - moderate cardiovascular risk")
           risk_score += 8
           recommendations.append("Moderate weight loss beneficial")
      
       # Gender factor
       if gender == "male" and age > 45:
           risk_score += 5
       elif gender == "female" and age > 55:
           risk_score += 5
      
       risk_level = "High" if risk_score > 40 else "Moderate" if risk_score > 20 else "Low"
      
       if risk_score == 0:
           recommendations.append("Continue regular health screenings")
           recommendations.append("Maintain heart-healthy diet")
      
       return {
           "risk_score": min(risk_score, 100),
           "risk_level": risk_level,
           "risk_factors": risk_factors if risk_factors else ["No significant cardiovascular risk factors detected"],
           "recommendations": recommendations,
           "timeframe": "5-10 years"
       }
  
   def _assess_diabetes_risk(self, labs: pd.DataFrame, age: int, bmi: float) -> Dict:
       """Assess Type 2 diabetes risk"""
       risk_factors = []
       risk_score = 0
       recommendations = []
      
       # Check glucose
       glucose = self._get_latest_test_value(labs, "glucose")
       hba1c = self._get_latest_test_value(labs, "hba1c")
      
       if glucose:
           if glucose >= 126:
               risk_factors.append(f"Fasting glucose {glucose} mg/dL indicates diabetes")
               risk_score += 50
               recommendations.append("Immediate consultation with endocrinologist required")
           elif glucose >= 100:
               risk_factors.append(f"Prediabetes range glucose ({glucose} mg/dL)")
               risk_score += 30
               recommendations.append("High risk - lifestyle changes critical to prevent diabetes")
           elif glucose >= 90:
               risk_factors.append(f"Elevated normal glucose ({glucose} mg/dL)")
               risk_score += 15
               recommendations.append("Monitor blood sugar regularly")
      
       if hba1c:
           if hba1c >= 6.5:
               risk_factors.append(f"HbA1c {hba1c}% indicates diabetes")
               risk_score += 50
           elif hba1c >= 5.7:
               risk_factors.append(f"Prediabetes HbA1c ({hba1c}%)")
               risk_score += 25
               recommendations.append("30-50% chance of developing diabetes in 10 years")
      
       # BMI factor
       if bmi > 30:
           risk_factors.append(f"Obesity (BMI {bmi}) - major diabetes risk factor")
           risk_score += 20
           recommendations.append("Weight loss of 5-10% can significantly reduce diabetes risk")
       elif bmi > 25:
           risk_factors.append(f"Overweight (BMI {bmi})")
           risk_score += 10
      
       # Age factor
       if age > 45:
           risk_score += 10
      
       risk_level = "High" if risk_score > 40 else "Moderate" if risk_score > 20 else "Low"
      
       if risk_score == 0:
           recommendations.append("Maintain healthy weight and exercise regularly")
           recommendations.append("Annual glucose screening recommended")
      
       return {
           "risk_score": min(risk_score, 100),
           "risk_level": risk_level,
           "risk_factors": risk_factors if risk_factors else ["No significant diabetes risk factors detected"],
           "recommendations": recommendations,
           "timeframe": "5-10 years"
       }
  
   def _assess_kidney_risk(self, labs: pd.DataFrame, meds: pd.DataFrame) -> Dict:
       """Assess chronic kidney disease risk"""
       risk_factors = []
       risk_score = 0
       recommendations = []
      
       creatinine = self._get_latest_test_value(labs, "creatinine")
       bun = self._get_latest_test_value(labs, "bun")
      
       if creatinine:
           if creatinine > 1.3:
               risk_factors.append(f"Elevated creatinine ({creatinine} mg/dL) - kidney function impairment")
               risk_score += 40
               recommendations.append("Nephrology consultation recommended")
               recommendations.append("Avoid NSAIDs (ibuprofen, naproxen)")
           elif creatinine > 1.2:
               risk_factors.append(f"Borderline high creatinine ({creatinine} mg/dL)")
               risk_score += 20
               recommendations.append("Monitor kidney function every 6 months")
      
       if bun:
           if bun > 25:
               risk_factors.append(f"Elevated BUN ({bun} mg/dL)")
               risk_score += 25
               recommendations.append("Stay well hydrated")
           elif bun > 20:
               risk_factors.append(f"Borderline high BUN ({bun} mg/dL)")
               risk_score += 10
      
       # Check for risky medications
       if not meds.empty:
           risky_meds = ["ibuprofen", "naproxen"]
           patient_meds_lower = [m.lower() for m in meds["medication_name"].tolist()]
          
           for med in risky_meds:
               if med in patient_meds_lower:
                   risk_factors.append(f"Taking {med.title()} - can harm kidneys with long-term use")
                   risk_score += 15
                   recommendations.append(f"Discuss alternatives to {med.title()} with doctor")
      
       risk_level = "High" if risk_score > 40 else "Moderate" if risk_score > 20 else "Low"
      
       if risk_score == 0:
           recommendations.append("Kidney function appears normal")
           recommendations.append("Continue routine monitoring")
      
       return {
           "risk_score": min(risk_score, 100),
           "risk_level": risk_level,
           "risk_factors": risk_factors if risk_factors else ["No significant kidney disease risk factors"],
           "recommendations": recommendations,
           "timeframe": "3-5 years"
       }
  
   def _assess_liver_risk(self, labs: pd.DataFrame, meds: pd.DataFrame) -> Dict:
       """Assess liver disease risk"""
       risk_factors = []
       risk_score = 0
       recommendations = []
      
       alt = self._get_latest_test_value(labs, "alt")
       ast = self._get_latest_test_value(labs, "ast")
      
       if alt:
           if alt > 100:
               risk_factors.append(f"Significantly elevated ALT ({alt} U/L) - possible liver damage")
               risk_score += 45
               recommendations.append("Hepatology consultation strongly recommended")
           elif alt > 55:
               risk_factors.append(f"Elevated ALT ({alt} U/L) - liver stress")
               risk_score += 30
               recommendations.append("Avoid alcohol completely")
               recommendations.append("Recheck liver function in 3 months")
           elif alt > 40:
               risk_factors.append(f"Mildly elevated ALT ({alt} U/L)")
               risk_score += 15
      
       if ast:
           if ast > 80:
               risk_factors.append(f"Significantly elevated AST ({ast} U/L)")
               risk_score += 40
           elif ast > 48:
               risk_factors.append(f"Elevated AST ({ast} U/L)")
               risk_score += 25
           elif ast > 40:
               risk_factors.append(f"Mildly elevated AST ({ast} U/L)")
               risk_score += 10
      
       # Check for liver-affecting medications
       if not meds.empty:
           liver_meds = ["atorvastatin", "omeprazole"]
           patient_meds_lower = [m.lower() for m in meds["medication_name"].tolist()]
          
           for med in liver_meds:
               if med in patient_meds_lower:
                   risk_factors.append(f"Taking {med.title()} - requires liver monitoring")
                   recommendations.append(f"Regular liver function tests needed with {med.title()}")
      
       risk_level = "High" if risk_score > 40 else "Moderate" if risk_score > 20 else "Low"
      
       if risk_score > 0:
           recommendations.append("Limit alcohol consumption")
           recommendations.append("Maintain healthy weight")
       else:
           recommendations.append("Liver function appears normal")
      
       return {
           "risk_score": min(risk_score, 100),
           "risk_level": risk_level,
           "risk_factors": risk_factors if risk_factors else ["No significant liver disease risk factors"],
           "recommendations": recommendations,
           "timeframe": "2-5 years"
       }
  
   def _assess_thyroid_risk(self, labs: pd.DataFrame) -> Dict:
       """Assess thyroid disorder risk"""
       risk_factors = []
       risk_score = 0
       recommendations = []
      
       tsh = self._get_latest_test_value(labs, "tsh")
       free_t4 = self._get_latest_test_value(labs, "free t4")
      
       if tsh:
           if tsh > 5.0:
               risk_factors.append(f"Elevated TSH ({tsh} mIU/L) - hypothyroidism risk")
               risk_score += 35
               recommendations.append("Endocrinology consultation recommended")
               recommendations.append("May need thyroid hormone replacement")
           elif tsh > 4.5:
               risk_factors.append(f"Borderline high TSH ({tsh} mIU/L) - subclinical hypothyroidism")
               risk_score += 20
               recommendations.append("Recheck thyroid function in 6 months")
           elif tsh < 0.4:
               risk_factors.append(f"Low TSH ({tsh} mIU/L) - hyperthyroidism risk")
               risk_score += 30
               recommendations.append("Evaluate for hyperthyroidism")
      
       if free_t4:
           if free_t4 < 0.8:
               risk_factors.append(f"Low Free T4 ({free_t4} ng/dL) - hypothyroidism")
               risk_score += 30
           elif free_t4 > 1.8:
               risk_factors.append(f"High Free T4 ({free_t4} ng/dL) - hyperthyroidism")
               risk_score += 30
      
       risk_level = "High" if risk_score > 30 else "Moderate" if risk_score > 15 else "Low"
      
       if risk_score == 0:
           recommendations.append("Thyroid function appears normal")
           recommendations.append("Routine screening every 5 years recommended")
      
       return {
           "risk_score": min(risk_score, 100),
           "risk_level": risk_level,
           "risk_factors": risk_factors if risk_factors else ["No thyroid disorder risk factors detected"],
           "recommendations": recommendations,
           "timeframe": "1-3 years"
       }
  
   def _assess_medication_risks(self, meds: pd.DataFrame) -> Dict:
       """Assess medication-related risks"""
       risk_factors = []
       risk_score = 0
       recommendations = []
      
       if meds.empty:
           return {
               "risk_score": 0,
               "risk_level": "Low",
               "risk_factors": ["No current medications"],
               "recommendations": ["Continue healthy lifestyle"],
               "timeframe": "N/A"
           }
      
       med_list = meds["medication_name"].str.lower().tolist()
      
       # NSAIDs risk
       nsaids = ["ibuprofen", "naproxen"]
       for nsaid in nsaids:
           if nsaid in med_list:
               risk_factors.append(f"{nsaid.title()} - long-term use increases stomach ulcer, kidney damage, and cardiovascular risk")
               risk_score += 20
               recommendations.append(f"Use {nsaid.title()} only as needed, not daily")
               recommendations.append("Consider alternatives like acetaminophen")
      
       # Statin risks
       if "atorvastatin" in med_list:
           risk_factors.append("Atorvastatin - small risk of muscle pain and liver issues")
           risk_score += 10
           recommendations.append("Report any unexplained muscle pain immediately")
           recommendations.append("Annual liver function tests recommended")
      
       # PPI risks
       if "omeprazole" in med_list:
           risk_factors.append("Omeprazole (PPI) - long-term use may affect nutrient absorption")
           risk_score += 8
           recommendations.append("Consider taking calcium and vitamin B12 supplements")
           recommendations.append("Discuss lowest effective dose with doctor")
      
       # Blood pressure medication
       if "lisinopril" in med_list:
           risk_factors.append("Lisinopril - monitor for persistent dry cough")
           risk_score += 5
           recommendations.append("Regular kidney function and potassium level checks needed")
      
       risk_level = "Moderate" if risk_score > 15 else "Low"
      
       return {
           "risk_score": min(risk_score, 100),
           "risk_level": risk_level,
           "risk_factors": risk_factors,
           "recommendations": recommendations if recommendations else ["Continue medications as prescribed"],
           "timeframe": "Ongoing"
       }
  
   def _assess_trend_risks(self, labs: pd.DataFrame, patient_id: str) -> Dict:
       """Assess risks based on lab value trends over time"""
       risk_factors = []
       risk_score = 0
       recommendations = []
      
       # Check glucose trend
       glucose_trend = self._get_test_trend(labs, "glucose")
       if glucose_trend == "increasing":
           risk_factors.append("Blood glucose trending upward - diabetes risk increasing")
           risk_score += 25
           recommendations.append("Implement diet changes now to prevent diabetes")
      
       # Check HbA1c trend
       hba1c_trend = self._get_test_trend(labs, "hba1c")
       if hba1c_trend == "increasing":
           risk_factors.append("HbA1c trending upward - prediabetes or diabetes developing")
           risk_score += 30
           recommendations.append("Urgent: Consult endocrinologist")
      
       # Check LDL trend
       ldl_trend = self._get_test_trend(labs, "ldl")
       if ldl_trend == "increasing":
           risk_factors.append("LDL cholesterol trending upward - cardiovascular risk increasing")
           risk_score += 20
           recommendations.append("Review diet and consider medication")
      
       # Check kidney function trends
       creatinine_trend = self._get_test_trend(labs, "creatinine")
       if creatinine_trend == "increasing":
           risk_factors.append("Creatinine trending upward - kidney function declining")
           risk_score += 35
           recommendations.append("Nephrology evaluation needed")
      
       # Check liver function trends
       alt_trend = self._get_test_trend(labs, "alt")
       if alt_trend == "increasing":
           risk_factors.append("ALT trending upward - liver stress increasing")
           risk_score += 30
           recommendations.append("Avoid alcohol and hepatotoxic substances")
      
       risk_level = "High" if risk_score > 40 else "Moderate" if risk_score > 20 else "Low"
      
       if risk_score == 0:
           recommendations.append("Lab values stable or improving - good trend")
      
       return {
           "risk_score": min(risk_score, 100),
           "risk_level": risk_level,
           "risk_factors": risk_factors if risk_factors else ["No concerning trends detected"],
           "recommendations": recommendations,
           "timeframe": "1-3 years"
       }
  
   def _categorize_risk(self, score: float) -> str:
       """Categorize overall risk level"""
       if score > 60:
           return "High Risk"
       elif score > 30:
           return "Moderate Risk"
       elif score > 10:
           return "Low Risk"
       else:
           return "Minimal Risk"
