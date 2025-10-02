from datetime import datetime

def calculate_bmr(weight_kg, height_cm, age, gender):
    """
    Calcula la Tasa Metabólica Basal usando la ecuación de Harris-Benedict
    
    Args:
        weight_kg: Peso en kilogramos
        height_cm: Altura en centímetros
        age: Edad en años
        gender: 'male' o 'female' (case insensitive)
    
    Returns:
        BMR en calorías por día
    """
    gender_lower = gender.lower() if gender else 'male'  # Convertir a minúsculas
    
    if gender_lower == 'male':
        bmr = 88.362 + (13.397 * weight_kg) + (4.799 * height_cm) - (5.677 * age)
    else:  # female
        bmr = 447.593 + (9.247 * weight_kg) + (3.098 * height_cm) - (4.330 * age)
    
    return round(bmr, 2)

def calculate_age(birth_date):
    """Calcula la edad a partir de la fecha de nacimiento"""
    today = datetime.now().date()
    age = today.year - birth_date.year
    
    # Ajustar si aún no ha pasado el cumpleaños este año
    if today.month < birth_date.month or (today.month == birth_date.month and today.day < birth_date.day):
        age -= 1
    
    return age