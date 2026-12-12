"""Front-desk triage: route to a department, ask department-specific questions,
raise red flags, and prepare a short note for the doctor.

This is a RULE-BASED helper, not a diagnosis tool. It never says what disease a
person has. It only (1) points to the right department, (2) collects the
details that department's doctor normally asks first, and (3) warns the
patient when an answer needs urgent attention.
"""

EMERGENCY_NUMBER = "112"                 # India single emergency number
MENTAL_HEALTH_HELPLINE = "Tele-MANAS 14416"

YN = ["No", "Yes"]


def q(id, text, label, kind, options=None, show_if=None, default=None, lo=None, hi=None):
    """One question. kind: yesno | choice | scale | number."""
    if kind == "yesno":
        options = YN
    return {"id": id, "text": text, "label": label, "kind": kind, "options": options or [],
            "show_if": show_if, "default": default, "lo": lo, "hi": hi}


def flag(qid, values, level, msg):
    """level: emergency | urgent | note. Fires when the answer to qid is in values."""
    return {"id": qid, "values": set(values), "level": level, "msg": msg}


# ---------------------------------------------------------------- questions asked to everyone
COMMON_Q = [
    q("duration", "How long has this problem been there?", "Duration", "choice",
      ["Less than 1 day", "1 to 3 days", "4 to 7 days", "1 to 4 weeks", "More than 1 month"]),
    q("severity", "On a scale of 1 to 10, how bad is it right now? (1 = barely, 10 = worst ever)",
      "Severity (1-10)", "scale", lo=1, hi=10, default=4),
    q("trend", "Since it started, is it getting better, staying the same or getting worse?",
      "Trend", "choice", ["Getting better", "About the same", "Getting worse"], default="About the same"),
]

SAFETY_Q = [
    q("allergy", "Do you have any allergy to medicines (for example penicillin or painkillers)?",
      "Medicine allergy", "yesno"),
    q("meds", "Are you taking any regular medicines right now?", "On regular medicines", "yesno"),
    q("pregnant", "Is there any chance of pregnancy at present?", "Possible pregnancy", "choice",
      ["No", "Yes", "Not sure"]),
]

EMERGENCY_CHECK = q(
    "emergency_now",
    "First, a safety check. Right now, do you have severe chest pain, trouble breathing, heavy bleeding, "
    "fainting or a serious injury?",
    "Emergency symptoms right now", "yesno")


# ---------------------------------------------------------------- departments
DEPARTMENTS = {
    "general": {
        "name": "General Medicine", "doctor": "Physician", "icon": "🩺",
        "area_label": "Fever, cold, weakness or general check-up",
        "keywords": ["fever", "bukhar", "cold", "weakness", "kamzori", "body ache", "tired", "fatigue",
                     "check up", "checkup", "viral", "flu", "vomit", "sugar", "infection"],
        "questions": [
            q("gen_fever", "Have you had fever in the last 3 days?", "Fever in last 3 days", "choice",
              ["No fever", "Mild (below 38 C / 100.4 F)", "High (38 C / 100.4 F or more)"]),
            q("gen_cough", "Do you have cough, cold or sore throat?", "Cough / cold / sore throat", "yesno"),
            q("gen_pain", "Do you have body ache or severe tiredness?", "Body ache / tiredness", "yesno"),
            q("gen_gi", "Any vomiting or loose motions?", "Vomiting / loose motions", "yesno"),
            q("gen_fluids", "Are you able to drink fluids and keep them down?", "Able to keep fluids down", "yesno",
              show_if=("gen_gi", {"Yes"})),
            q("gen_contact", "Has anyone around you (home or work) had a similar illness recently?",
              "Similar illness around", "yesno"),
            q("gen_neck", "Along with fever, do you have a stiff neck, confusion or a fit (seizure)?",
              "Fever with stiff neck / confusion / fit", "yesno", show_if=("gen_fever", {"Mild (below 38 C / 100.4 F)", "High (38 C / 100.4 F or more)"})),
        ],
        "red_flags": [
            flag("gen_neck", ["Yes"], "emergency", "Fever with a stiff neck, confusion or a fit needs emergency care."),
            flag("gen_fluids", ["No"], "urgent", "Not able to keep fluids down can lead to dehydration. The doctor should see you soon."),
            flag("gen_fever", ["High (38 C / 100.4 F or more)"], "note", "High fever reported."),
        ],
    },
    "eye": {
        "name": "Eye (Ophthalmology)", "doctor": "Eye specialist", "icon": "👁️",
        "area_label": "Eyes or vision",
        "keywords": ["eye", "eyes", "vision", "blurry", "blur", "aankh", "ankh", "sight", "glasses", "spectacle",
                     "cataract", "red eye", "watering", "squint", "floaters", "lens", "eyesight"],
        "questions": [
            q("eye_side", "Which eye is bothering you?", "Eye affected", "choice", ["Right", "Left", "Both"]),
            q("eye_issue", "What best describes the problem?", "Main eye problem", "choice",
              ["Blurred or reduced vision", "Pain", "Redness or discharge", "Watering or itching",
               "Seeing flashes or floaters", "Double vision", "Injury", "Routine check-up or new glasses"]),
            q("eye_sudden", "Did you lose vision suddenly (over minutes or hours) in one or both eyes?",
              "Sudden vision loss", "yesno"),
            q("eye_flash", "Are you seeing new flashes of light, many new floaters or a dark curtain over your vision?",
              "Flashes / new floaters / curtain", "yesno"),
            q("eye_injury", "Was there any injury, chemical splash or something entering the eye?",
              "Injury / chemical / foreign body", "yesno"),
            q("eye_light", "Is bright light painful for you?", "Light sensitivity", "yesno"),
            q("eye_lens", "Do you use glasses or contact lenses?", "Glasses / lenses", "choice",
              ["No", "Glasses", "Contact lenses"]),
            q("eye_last", "When was your last eye check-up?", "Last eye check-up", "choice",
              ["Within 1 year", "1 to 2 years ago", "More than 2 years ago", "Never"]),
        ],
        "red_flags": [
            flag("eye_sudden", ["Yes"], "emergency", "Sudden loss of vision needs emergency eye care today."),
            flag("eye_injury", ["Yes"], "emergency",
                 "Eye injury or chemical splash needs urgent care. For a chemical splash, rinse the eye with clean running water while you get help."),
            flag("eye_flash", ["Yes"], "urgent", "New flashes, floaters or a dark curtain should be seen by an eye doctor the same day."),
            flag("eye_light", ["Yes"], "note", "Light sensitivity reported."),
        ],
    },
    "ent": {
        "name": "Ear, Nose and Throat (ENT)", "doctor": "ENT specialist", "icon": "👂",
        "area_label": "Ear, nose or throat",
        "keywords": ["ear", "kaan", "hearing", "nose", "naak", "throat", "gala", "sinus", "nosebleed", "tonsil",
                     "voice", "swallow", "blocked nose", "ringing", "tinnitus", "earache"],
        "questions": [
            q("ent_issue", "Which one is the main problem?", "Main ENT problem", "choice",
              ["Ear pain or discharge", "Reduced hearing or ringing", "Blocked or runny nose", "Nosebleed",
               "Sore throat or pain on swallowing", "Voice change", "Something stuck in ear, nose or throat"]),
            q("ent_side", "Which side?", "Side", "choice", ["Right", "Left", "Both"],
              show_if=("ent_issue", {"Ear pain or discharge", "Reduced hearing or ringing"})),
            q("ent_hearing", "Did your hearing drop suddenly in the last few days?", "Sudden hearing loss", "yesno",
              show_if=("ent_issue", {"Reduced hearing or ringing"})),
            q("ent_bleed", "Has the nose been bleeding for more than 20 minutes at a stretch?", "Nosebleed over 20 min", "yesno",
              show_if=("ent_issue", {"Nosebleed"})),
            q("ent_breath", "Do you have trouble breathing, or can you not swallow even your saliva?",
              "Trouble breathing / swallowing saliva", "yesno"),
            q("ent_fever", "Do you have fever?", "Fever", "yesno"),
            q("ent_voice", "Has the hoarse voice lasted more than 3 weeks?", "Voice change over 3 weeks", "yesno",
              show_if=("ent_issue", {"Voice change"})),
            q("ent_dizzy", "Do you also have spinning dizziness?", "Spinning dizziness", "yesno"),
        ],
        "red_flags": [
            flag("ent_breath", ["Yes"], "emergency", "Trouble breathing or not being able to swallow saliva needs emergency care."),
            flag("ent_bleed", ["Yes"], "urgent", "A nosebleed over 20 minutes needs urgent care. Sit leaning forward and pinch the soft part of the nose until you are seen."),
            flag("ent_hearing", ["Yes"], "urgent", "Sudden hearing loss is best seen within a day or two."),
            flag("ent_voice", ["Yes"], "note", "Voice change for more than 3 weeks should be examined."),
        ],
    },
    "skin": {
        "name": "Skin (Dermatology)", "doctor": "Skin specialist", "icon": "🧴",
        "area_label": "Skin, hair or nails",
        "keywords": ["skin", "rash", "itch", "itching", "khujli", "chamdi", "acne", "pimple", "hair fall", "hair",
                     "fungal", "ringworm", "boil", "allergy", "hives", "nail", "dandruff", "pigmentation", "eczema"],
        "questions": [
            q("skin_issue", "What is the main problem?", "Main skin problem", "choice",
              ["Rash or itching", "Acne or pimples", "Hair fall or scalp problem", "Fungal infection (ringworm)",
               "Boils or wound", "Patches or colour change", "Nail problem", "Hives (raised itchy welts)"]),
            q("skin_area", "Where is it mostly?", "Body area", "choice",
              ["Face", "Scalp", "Hands or feet", "Trunk or back", "Folds (groin, underarm)", "Many places"]),
            q("skin_spread", "Is it spreading to new areas?", "Spreading", "yesno"),
            q("skin_trigger", "Did it start after a new medicine, soap, cream, food or insect bite?",
              "New trigger", "yesno"),
            q("skin_blister", "Are there blisters, peeling skin or sores in the mouth or eyes?",
              "Blisters / peeling / mouth or eye sores", "yesno"),
            q("skin_fever", "Do you have fever along with the rash?", "Fever with rash", "yesno"),
            q("skin_swelling", "Is there swelling of lips, face or tongue, or any trouble breathing?",
              "Swelling of lips/face or trouble breathing", "yesno"),
            q("skin_family", "Does anyone in your family have a similar skin problem?", "Family history", "yesno"),
        ],
        "red_flags": [
            flag("skin_swelling", ["Yes"], "emergency", "Swelling of lips, face or tongue, or trouble breathing needs emergency care."),
            flag("skin_blister", ["Yes"], "urgent", "Blisters, peeling skin or sores in the mouth or eyes should be seen urgently."),
            flag("skin_fever", ["Yes"], "urgent", "Rash with fever should be seen soon."),
        ],
    },
    "ortho": {
        "name": "Bones and Joints (Orthopaedics)", "doctor": "Bone and joint specialist", "icon": "🦴",
        "area_label": "Bones, joints, back or muscle pain",
        "keywords": ["bone", "joint", "knee", "ghutna", "back pain", "kamar", "shoulder", "neck pain", "fracture",
                     "sprain", "ankle", "hip", "arthritis", "muscle", "swelling", "twisted", "hand pain", "leg pain"],
        "questions": [
            q("ortho_site", "Which part of the body is it?", "Affected part", "choice",
              ["Neck", "Back", "Shoulder", "Elbow, wrist or hand", "Hip", "Knee", "Ankle or foot"]),
            q("ortho_cause", "How did it start?", "How it started", "choice",
              ["Fall or injury", "Sudden twist or lifting", "Slowly, with no injury", "After heavy activity or sport"]),
            q("ortho_deform", "Is the part visibly bent out of shape, or can you not put weight or use it at all?",
              "Deformity / cannot bear weight or use", "yesno"),
            q("ortho_swelling", "Is there swelling or bruising?", "Swelling / bruising", "yesno"),
            q("ortho_numb", "Do you have numbness, tingling or weakness in an arm or leg?", "Numbness / weakness", "yesno"),
            q("ortho_bladder", "Do you have back pain together with loss of control of urine or stools?",
              "Back pain with bladder/bowel loss", "yesno", show_if=("ortho_site", {"Back", "Neck"})),
            q("ortho_morning", "Is it stiffest in the morning (for more than 30 minutes)?", "Morning stiffness", "yesno"),
            q("ortho_night", "Does it wake you up at night?", "Night pain", "yesno"),
        ],
        "red_flags": [
            flag("ortho_bladder", ["Yes"], "emergency", "Back pain with loss of urine or stool control needs emergency care."),
            flag("ortho_deform", ["Yes"], "urgent", "A bent-looking limb or being unable to use it may be a fracture. Keep it still and get it checked today."),
            flag("ortho_numb", ["Yes"], "note", "Numbness or weakness reported."),
        ],
    },
    "cardio": {
        "name": "Heart and Blood Pressure (Cardiology)", "doctor": "Heart specialist", "icon": "❤️",
        "area_label": "Heart, chest pain or blood pressure",
        "keywords": ["heart", "chest pain", "seena", "palpitation", "blood pressure", "bp", "dil", "cholesterol",
                     "fainting", "swollen feet", "irregular heartbeat", "breathless", "angina"],
        "questions": [
            q("cardio_pain", "Do you get chest pain or pressure?", "Chest pain", "choice",
              ["No", "Only when I exert myself", "Also at rest"]),
            q("cardio_radiate", "Does the pain spread to the arm, jaw or back, or come with sweating?",
              "Pain spreading to arm/jaw or with sweating", "yesno", show_if=("cardio_pain", {"Only when I exert myself", "Also at rest"})),
            q("cardio_breath", "Do you get breathless?", "Breathlessness", "choice",
              ["No", "On climbing stairs or walking fast", "On light activity", "Even at rest"]),
            q("cardio_palp", "Do you feel your heart racing or skipping beats?", "Palpitations", "yesno"),
            q("cardio_faint", "Have you fainted or nearly fainted recently?", "Fainting", "yesno"),
            q("cardio_swell", "Are your feet or ankles swollen?", "Swollen feet", "yesno"),
            q("cardio_bp", "Has a doctor told you that you have high blood pressure or high cholesterol?",
              "Known high BP / cholesterol", "yesno"),
            q("cardio_family", "Has a close relative had heart disease before the age of 55?", "Family heart disease", "yesno"),
            q("cardio_smoke", "Do you smoke or chew tobacco?", "Tobacco use", "yesno"),
        ],
        "red_flags": [
            flag("cardio_radiate", ["Yes"], "emergency", "Chest pain spreading to the arm or jaw, or with sweating, needs emergency care now."),
            flag("cardio_pain", ["Also at rest"], "emergency", "Chest pain at rest needs emergency care."),
            flag("cardio_breath", ["Even at rest"], "emergency", "Breathlessness at rest needs emergency care."),
            flag("cardio_faint", ["Yes"], "urgent", "Fainting should be checked urgently."),
        ],
    },
    "gastro": {
        "name": "Stomach and Digestion (Gastroenterology)", "doctor": "Digestive specialist", "icon": "🍽️",
        "area_label": "Stomach, digestion or liver",
        "keywords": ["stomach", "pet", "acidity", "gas", "constipation", "loose motion", "diarrhoea", "diarrhea",
                     "vomiting", "abdomen", "belly", "digestion", "liver", "jaundice", "bloating", "heartburn", "ulcer", "piles"],
        "questions": [
            q("gi_issue", "What is the main problem?", "Main digestive problem", "choice",
              ["Burning or acidity", "Stomach pain", "Vomiting", "Loose motions", "Constipation",
               "Bloating or gas", "Yellow eyes or skin (jaundice)", "Trouble swallowing"]),
            q("gi_blood", "Have you vomited blood, or are your stools black or have blood in them?",
              "Blood in vomit / black or bloody stools", "yesno"),
            q("gi_fluids", "Can you drink fluids and keep them down?", "Able to keep fluids down", "yesno"),
            q("gi_weight", "Have you lost weight without trying in the last few months?", "Unintended weight loss", "yesno"),
            q("gi_food", "Is the pain related to meals?", "Related to meals", "choice",
              ["Not related", "Worse after eating", "Better after eating", "Wakes me at night"],
              show_if=("gi_issue", {"Burning or acidity", "Stomach pain"})),
            q("gi_fever", "Do you have fever?", "Fever", "yesno"),
            q("gi_alcohol", "Do you drink alcohol regularly?", "Regular alcohol", "yesno"),
            q("gi_painkiller", "Do you take painkillers (like ibuprofen or diclofenac) often?", "Frequent painkillers", "yesno"),
        ],
        "red_flags": [
            flag("gi_blood", ["Yes"], "emergency", "Vomiting blood, or black or bloody stools, needs emergency care."),
            flag("gi_fluids", ["No"], "urgent", "Not being able to keep fluids down can lead to dehydration. You should be seen soon."),
            flag("gi_weight", ["Yes"], "note", "Unintended weight loss reported."),
            flag("gi_issue", ["Yellow eyes or skin (jaundice)", "Trouble swallowing"], "note", "This symptom needs a proper examination."),
        ],
    },
    "resp": {
        "name": "Chest and Breathing (Pulmonology)", "doctor": "Chest specialist", "icon": "🫁",
        "area_label": "Cough, breathing or asthma",
        "keywords": ["cough", "khansi", "breathing", "breathless", "asthma", "wheeze", "chest", "tb", "phlegm",
                     "sputum", "saans", "smoker", "bronchitis", "shortness of breath"],
        "questions": [
            q("resp_cough", "How long have you had the cough?", "Cough duration", "choice",
              ["No cough", "Less than 1 week", "1 to 3 weeks", "More than 3 weeks"]),
            q("resp_blood", "Are you coughing up blood?", "Coughing blood", "yesno",
              show_if=("resp_cough", {"Less than 1 week", "1 to 3 weeks", "More than 3 weeks"})),
            q("resp_breath", "How is your breathing?", "Breathing", "choice",
              ["Normal", "Short of breath on exertion", "Short of breath on light activity",
               "Cannot speak a full sentence without stopping"]),
            q("resp_wheeze", "Do you hear a whistling sound (wheeze) when you breathe?", "Wheeze", "yesno"),
            q("resp_fever", "Do you have fever, night sweats or recent weight loss?", "Fever / night sweats / weight loss", "yesno"),
            q("resp_smoke", "Do you smoke, or are you exposed to a lot of smoke or dust?", "Smoke / dust exposure", "yesno"),
            q("resp_tb", "Has anyone close to you been treated for TB?", "TB contact", "yesno"),
            q("resp_asthma", "Do you already have asthma or another chest condition?", "Known chest condition", "yesno"),
        ],
        "red_flags": [
            flag("resp_breath", ["Cannot speak a full sentence without stopping"], "emergency", "Not being able to speak a full sentence needs emergency care."),
            flag("resp_blood", ["Yes"], "urgent", "Coughing blood should be seen urgently."),
            flag("resp_cough", ["More than 3 weeks"], "note", "A cough lasting over 3 weeks usually needs a chest examination and tests."),
            flag("resp_breath", ["Short of breath on light activity"], "urgent", "Breathlessness on light activity should be seen soon."),
        ],
    },
    "neuro": {
        "name": "Head and Nerves (Neurology)", "doctor": "Nerve specialist", "icon": "🧠",
        "area_label": "Headache, dizziness, numbness or fits",
        "keywords": ["headache", "sar dard", "migraine", "dizzy", "dizziness", "chakkar", "numbness", "tingling",
                     "seizure", "fits", "epilepsy", "memory", "tremor", "shaking", "paralysis", "weakness in arm"],
        "questions": [
            q("neuro_issue", "What is the main problem?", "Main nerve problem", "choice",
              ["Headache or migraine", "Dizziness", "Numbness or tingling", "Fits (seizures)",
               "Memory problems", "Tremor or shaking", "Weakness in a limb"]),
            q("neuro_stroke", "Right now, do you have weakness on one side, a drooping face or slurred speech?",
              "One-sided weakness / drooping face / slurred speech", "yesno"),
            q("neuro_worst", "Is this the sudden, worst headache of your life?", "Sudden worst headache", "yesno",
              show_if=("neuro_issue", {"Headache or migraine"})),
            q("neuro_pattern", "How often do the headaches come?", "Headache pattern", "choice",
              ["Rarely", "A few times a month", "Weekly", "Almost daily"],
              show_if=("neuro_issue", {"Headache or migraine"})),
            q("neuro_vision", "Is there vision change, vomiting or light sensitivity with it?", "Vision change / vomiting / light sensitivity", "yesno",
              show_if=("neuro_issue", {"Headache or migraine"})),
            q("neuro_fit", "Have you had a fit or blackout before?", "Earlier fit / blackout", "yesno"),
            q("neuro_head", "Was there a head injury in the last few weeks?", "Recent head injury", "yesno"),
            q("neuro_sleep", "Are you sleeping well, and is stress high at the moment?", "Sleep / stress", "choice",
              ["Sleeping well, low stress", "Poor sleep", "High stress", "Both poor sleep and high stress"]),
        ],
        "red_flags": [
            flag("neuro_stroke", ["Yes"], "emergency", "One-sided weakness, a drooping face or slurred speech can be a stroke. Call emergency services now."),
            flag("neuro_worst", ["Yes"], "emergency", "A sudden, worst-ever headache needs emergency care."),
            flag("neuro_head", ["Yes"], "urgent", "A recent head injury with these symptoms should be checked soon."),
            flag("neuro_vision", ["Yes"], "note", "Vision change, vomiting or light sensitivity reported with the headache."),
        ],
    },
    "women": {
        "name": "Women's Health (Gynaecology and Obstetrics)", "doctor": "Women's health specialist", "icon": "🌸",
        "area_label": "Periods, pregnancy or women's health",
        "keywords": ["period", "periods", "menstrual", "mahwari", "pregnant", "pregnancy", "gynae", "gynaecology",
                     "vaginal", "white discharge", "pcos", "menopause", "pelvic", "contraception", "antenatal"],
        "only_for": {"gender": "Female", "min_age": 10},
        "questions": [
            q("w_issue", "What is the main reason?", "Main reason", "choice",
              ["Irregular or missed periods", "Heavy or painful periods", "Pregnancy check-up or antenatal care",
               "Discharge or itching", "Lower abdominal pain", "Menopause symptoms", "Family planning advice"]),
            q("w_lmp", "When did your last period start?", "Last period", "choice",
              ["Within the last 2 weeks", "2 to 6 weeks ago", "More than 6 weeks ago", "Not applicable"]),
            q("w_preg", "Are you currently pregnant?", "Currently pregnant", "choice", ["No", "Yes", "Not sure"]),
            q("w_bleed", "Are you soaking through a pad every hour, or passing large clots?", "Very heavy bleeding", "yesno"),
            q("w_pregpain", "Are you pregnant with bleeding, severe abdominal pain or reduced baby movements?",
              "Pregnancy with bleeding / severe pain / reduced movement", "yesno", show_if=("w_preg", {"Yes"})),
            q("w_cycle", "Are your periods usually regular?", "Regular cycles", "yesno"),
            q("w_fever", "Do you have fever with lower abdominal pain or foul-smelling discharge?", "Fever with pelvic pain / discharge", "yesno"),
        ],
        "red_flags": [
            flag("w_bleed", ["Yes"], "emergency", "Very heavy bleeding needs emergency care."),
            flag("w_pregpain", ["Yes"], "emergency", "Bleeding, severe pain or reduced baby movements in pregnancy needs urgent care now."),
            flag("w_fever", ["Yes"], "urgent", "Fever with pelvic pain or discharge should be seen soon."),
        ],
    },
    "dental": {
        "name": "Dental", "doctor": "Dentist", "icon": "🦷",
        "area_label": "Teeth or gums",
        "keywords": ["tooth", "teeth", "daant", "dant", "gum", "gums", "dental", "cavity", "braces", "wisdom",
                     "toothache", "root canal", "mouth ulcer", "jaw"],
        "questions": [
            q("den_issue", "What is the problem?", "Main dental problem", "choice",
              ["Toothache", "Bleeding or swollen gums", "Broken or knocked-out tooth", "Bad breath or stains",
               "Wisdom tooth", "Braces or alignment", "Routine check-up and cleaning"]),
            q("den_pain", "What does the pain feel like?", "Type of pain", "choice",
              ["No pain", "Sharp pain with cold or hot", "Constant throbbing", "Pain on biting"],
              show_if=("den_issue", {"Toothache", "Wisdom tooth"})),
            q("den_swell", "Is your face or jaw swollen?", "Face / jaw swelling", "yesno"),
            q("den_breath", "Is the swelling making it hard to swallow or breathe, or do you have fever?",
              "Swelling with trouble swallowing/breathing or fever", "yesno", show_if=("den_swell", {"Yes"})),
            q("den_knock", "Did a tooth get knocked out in the last hour or two?", "Tooth knocked out recently", "yesno",
              show_if=("den_issue", {"Broken or knocked-out tooth"})),
            q("den_last", "When did you last see a dentist?", "Last dental visit", "choice",
              ["Within 6 months", "6 to 12 months ago", "More than a year ago", "Never"]),
            q("den_brush", "How often do you brush?", "Brushing", "choice", ["Twice a day", "Once a day", "Less often"]),
        ],
        "red_flags": [
            flag("den_breath", ["Yes"], "emergency", "A swollen face with trouble swallowing or breathing, or with fever, needs emergency care."),
            flag("den_knock", ["Yes"], "urgent", "A knocked-out tooth is time-critical. Keep it in milk or saliva, do not scrub it, and come in immediately."),
            flag("den_swell", ["Yes"], "note", "Facial swelling reported."),
        ],
    },
    "mental": {
        "name": "Mental Wellbeing (Psychiatry and Counselling)", "doctor": "Mental health professional", "icon": "💬",
        "area_label": "Mood, stress, anxiety or sleep",
        "keywords": ["stress", "anxiety", "depressed", "depression", "sad", "panic", "sleep", "insomnia", "mood",
                     "tension", "overthinking", "addiction", "mental", "low mood", "fear", "anger"],
        "questions": [
            q("mh_issue", "What would you like help with?", "Main concern", "choice",
              ["Feeling low or sad", "Anxiety or panic", "Stress or burnout", "Sleep problems",
               "Anger or mood swings", "Alcohol or substance use", "Not sure"]),
            q("mh_weeks", "Have you felt this way for more than 2 weeks?", "More than 2 weeks", "yesno"),
            q("mh_sleep", "How many hours do you usually sleep?", "Usual sleep", "choice",
              ["Less than 4 hours", "4 to 6 hours", "6 to 8 hours", "More than 8 hours"]),
            q("mh_interest", "Have you lost interest in things you usually enjoy?", "Loss of interest", "yesno"),
            q("mh_daily", "Is this affecting your studies, work or daily routine?", "Affecting daily life", "yesno"),
            q("mh_support", "Is there someone you can talk to about it?", "Has someone to talk to", "yesno"),
            q("mh_harm", "Have you had thoughts of harming yourself or of not wanting to live?",
              "Thoughts of self-harm", "yesno"),
        ],
        "red_flags": [
            flag("mh_harm", ["Yes"], "emergency",
                 f"Thank you for telling us. You are not alone and help is available right now. Please tell the front desk now, "
                 f"or call {MENTAL_HEALTH_HELPLINE} or {EMERGENCY_NUMBER}. Please stay with someone you trust."),
            flag("mh_weeks", ["Yes"], "note", "Symptoms for more than 2 weeks reported."),
        ],
    },
    "peds": {
        "name": "Child Health (Paediatrics)", "doctor": "Child specialist", "icon": "🧒",
        "area_label": "Child health",
        "keywords": ["child", "baby", "infant", "toddler", "vaccination", "vaccine", "bachcha", "growth"],
        "only_for": {"max_age": 13},
        "questions": [
            q("ped_issue", "What is the main concern for the child?", "Main concern", "choice",
              ["Fever or infection", "Cough, cold or breathing", "Vomiting or loose motions", "Skin problem",
               "Eating or growth concern", "Vaccination", "Routine check-up"]),
            q("ped_active", "Is the child playful and alert, or unusually sleepy and hard to wake?",
              "Alertness", "choice", ["Playful and alert", "Quieter than usual", "Very sleepy or hard to wake"]),
            q("ped_drink", "Is the child drinking or feeding normally?", "Drinking / feeding normally", "yesno"),
            q("ped_breath", "Is the child breathing fast, or is the chest pulling in with each breath?",
              "Fast breathing / chest pulling in", "yesno"),
            q("ped_fever", "Does the child have fever?", "Fever", "yesno"),
            q("ped_fit", "Has the child had a fit (convulsion)?", "Fit", "yesno"),
            q("ped_vacc", "Are vaccinations up to date?", "Vaccinations up to date", "choice", ["Yes", "No", "Not sure"]),
        ],
        "red_flags": [
            flag("ped_active", ["Very sleepy or hard to wake"], "emergency", "A child who is very sleepy or hard to wake needs emergency care."),
            flag("ped_breath", ["Yes"], "emergency", "Fast breathing or a pulling-in chest in a child needs emergency care."),
            flag("ped_fit", ["Yes"], "emergency", "A fit in a child needs urgent care."),
            flag("ped_drink", ["No"], "urgent", "A child who is not drinking or feeding should be seen soon."),
        ],
    },
}

GENERAL_FALLBACK = "general"


# ---------------------------------------------------------------- routing

def department_options(age, gender):
    """(key, label) choices shown to the patient for 'what is the problem about'."""
    out = []
    for key, d in DEPARTMENTS.items():
        rule = d.get("only_for", {})
        if "gender" in rule and gender != rule["gender"]:
            continue
        if "min_age" in rule and age < rule["min_age"]:
            continue
        if "max_age" in rule and age > rule["max_age"]:
            continue
        if key == "peds":
            continue     # children are routed automatically, see route_department
        out.append((key, f"{d['icon']}  {d['area_label']}"))
    return out


def route_department(age, gender, area):
    """Final department for the visit and a short note explaining the choice.

    Children under 14 go to Paediatrics, except for eye and dental problems,
    which stay with their own specialist.
    """
    if area not in DEPARTMENTS:
        area = GENERAL_FALLBACK
    if age <= 13 and area not in ("eye", "dental"):
        return "peds", f"Patient is {age} years old, so a child specialist will see them (area chosen: {DEPARTMENTS[area]['name']})."
    return area, ""


def suggest_department(text, age=30, gender="Female"):
    """Very simple keyword match for the free-text box. Returns [(key, score), ...] best first."""
    t = " " + (text or "").lower() + " "
    allowed = {k for k, _ in department_options(age, gender)}
    scores = []
    for key in allowed:
        s = sum(1 for kw in DEPARTMENTS[key]["keywords"] if kw in t)
        if s:
            scores.append((key, s))
    return sorted(scores, key=lambda x: -x[1])


# ---------------------------------------------------------------- questions and flags

def visible(question, answers):
    cond = question.get("show_if")
    if not cond:
        return True
    qid, allowed = cond
    return answers.get(qid) in allowed


def department_questions(dept_key, answers=None):
    """Department questions that apply for the answers given so far."""
    answers = answers or {}
    return [qq for qq in DEPARTMENTS[dept_key]["questions"] if visible(qq, answers)]


def evaluate_flags(dept_key, answers):
    """All red flags that fired, most serious first."""
    order = {"emergency": 0, "urgent": 1, "note": 2}
    fired = []
    if answers.get("emergency_now") == "Yes":
        fired.append({"level": "emergency", "msg": "You reported an emergency symptom right now (severe chest pain, trouble breathing, heavy bleeding, fainting or a serious injury)."})
    for f in DEPARTMENTS[dept_key]["red_flags"]:
        qq = next((x for x in DEPARTMENTS[dept_key]["questions"] if x["id"] == f["id"]), None)
        if qq is not None and not visible(qq, answers):
            continue          # the question was never asked, so the old answer must not count
        if answers.get(f["id"]) in f["values"]:
            fired.append({"level": f["level"], "msg": f["msg"]})
    if answers.get("severity", 0) >= 9:
        fired.append({"level": "urgent", "msg": "Severity reported as 9 or 10 out of 10."})
    if answers.get("trend") == "Getting worse" and answers.get("duration") in ("Less than 1 day", "1 to 3 days") and answers.get("severity", 0) >= 7:
        fired.append({"level": "urgent", "msg": "Symptoms are getting worse quickly."})
    return sorted(fired, key=lambda x: order[x["level"]])


def top_level(fired):
    for lvl in ("emergency", "urgent", "note"):
        if any(f["level"] == lvl for f in fired):
            return lvl
    return None


# ---------------------------------------------------------------- doctor note

def build_summary(profile, dept_key, answers, flags, risk=None, note=""):
    """Plain-text note for the doctor. profile: dict with age, gender, visit_type, history flags."""
    d = DEPARTMENTS[dept_key]
    L = []
    L.append("PRE-VISIT SUMMARY (prepared by the front-desk assistant, not a diagnosis)")
    L.append("=" * 64)
    L.append(f"Department      : {d['name']}  ({d['doctor']})")
    L.append(f"Patient         : {profile['age']} years, {profile['gender']}")
    L.append(f"Visit type      : {profile['visit_type']}")
    if note:
        L.append(f"Routing note    : {note}")
    L.append("")
    L.append("PROBLEM")
    L.append(f"  Duration      : {answers.get('duration', '-')}")
    L.append(f"  Severity      : {answers.get('severity', '-')}/10")
    L.append(f"  Trend         : {answers.get('trend', '-')}")
    L.append("")
    L.append(f"{d['name'].upper()} - DETAILS")
    for qq in department_questions(dept_key, answers):
        if qq["id"] in answers:
            L.append(f"  {qq['label']:<50}: {answers[qq['id']]}")
    L.append("")
    L.append("SAFETY AND HISTORY")
    L.append(f"  Medicine allergy        : {answers.get('allergy', '-')}")
    if answers.get("allergy_detail"):
        L.append(f"  Allergy detail          : {answers['allergy_detail']}")
    L.append(f"  Regular medicines       : {answers.get('meds', '-')}")
    if answers.get("meds_detail"):
        L.append(f"  Medicine detail         : {answers['meds_detail']}")
    if profile["gender"] == "Female" and 12 <= profile["age"] <= 50:
        L.append(f"  Possible pregnancy      : {answers.get('pregnant', '-')}")
    conds = [n for n, k in (("Hypertension", "Hipertension"), ("Diabetes", "Diabetes"), ("Alcohol use", "Alcoholism")) if profile.get(k)]
    if profile.get("Handcap"):
        conds.append(f"Disability level {profile['Handcap']}")
    L.append(f"  Known conditions        : {', '.join(conds) if conds else 'None reported'}")
    L.append("")
    L.append("ALERTS")
    if flags:
        for f in flags:
            L.append(f"  [{f['level'].upper()}] {f['msg']}")
    else:
        L.append("  None")
    if risk is not None:
        L.append("")
        L.append("ATTENDANCE")
        L.append(f"  Estimated no-show risk  : {risk:.0%}")
    L.append("")
    L.append("Patient's answers are self-reported and must be confirmed by the doctor.")
    return "\n".join(L)


# ---------------------------------------------------------------- plan for the front desk

def risk_tier(risk, low=0.35, high=0.50):
    if risk >= high:
        return "High"
    if risk >= low:
        return "Medium"
    return "Low"


def action_plan(risk, flags, profile, answers):
    """Short, concrete to-do list for the front desk. Returns a list of strings."""
    plan = []
    lvl = top_level(flags)
    if lvl == "emergency":
        plan.append("Do not keep this patient in the normal queue. Alert the doctor or emergency desk immediately.")
    elif lvl == "urgent":
        plan.append("Ask the doctor to see this patient today, ahead of routine appointments.")
    tier = risk_tier(risk)
    if tier == "High":
        plan.append("High no-show risk: confirm by phone one day before and keep a backup patient on the waiting list.")
    elif tier == "Medium":
        plan.append("Medium no-show risk: send a reminder and ask the patient to reply to confirm.")
    else:
        plan.append("Low no-show risk: the normal reminder is enough.")
    if profile.get("wait_days", 0) >= 14:
        plan.append("The wait is long. Offer an earlier slot if one opens up.")
    if profile.get("prev_noshows", 0) >= 1:
        plan.append("The patient has missed before. A personal call works better than an automatic message.")
    if answers.get("travel") == "More than 60 minutes":
        plan.append("The patient lives far away. Offer a convenient time slot, or a phone or video consultation if the doctor agrees.")
    if profile.get("age", 0) >= 70:
        plan.append("Older patient: ask whether someone can accompany them, and confirm the visit by phone.")
    return plan
