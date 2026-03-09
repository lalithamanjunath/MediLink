from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import engine, SessionLocal
import models
from routers import auth, patients, qrcode, emergency, chatbot
from auth import hash_password
import uuid
from datetime import datetime

# Create all tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="MediLink API",
    description="Emergency Medical Record Access System",
    version="1.0.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(patients.router, prefix="/patient", tags=["Patient"])
app.include_router(qrcode.router, prefix="/qrcode", tags=["QR Code"])
app.include_router(emergency.router, prefix="/emergency", tags=["Emergency"])
app.include_router(chatbot.router, prefix="/chatbot", tags=["Chatbot"])


@app.get("/")
def root():
    return {"message": "Welcome to MediLink API", "docs": "/docs"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "service": "MediLink API"}


def seed_database():
    """Seed with 2 demo patients for testing."""
    db = SessionLocal()
    try:
        # Check if already seeded
        existing = db.query(models.User).filter(models.User.email == "john.doe@demo.com").first()
        if existing:
            return

        # Demo Patient 1 - John Doe (cardiac patient with multiple conditions)
        patient1 = models.User(
            name="John Doe",
            email="john.doe@demo.com",
            password_hash=hash_password("demo1234"),
            role="patient",
        )
        db.add(patient1)
        db.flush()

        profile1 = models.MedicalProfile(
            user_id=patient1.id,
            blood_group="O+",
            date_of_birth="1975-06-15",
            allergies="Penicillin (severe anaphylaxis), Aspirin (causes hives), Shellfish",
            current_medications="Metoprolol 50mg (twice daily), Atorvastatin 40mg (nightly), Lisinopril 10mg (morning), Metformin 500mg (with meals)",
            chronic_conditions="Type 2 Diabetes (diagnosed 2015), Hypertension, Coronary Artery Disease",
            surgical_history="Coronary Artery Bypass Graft (CABG) - 2020, Appendectomy - 1998",
            immunization_records="COVID-19 (Pfizer, 2021, 2022), Flu vaccine (annual), Pneumococcal vaccine (2022)",
            psychiatric_medications="None",
            emergency_contact_name="Mary Doe",
            emergency_contact_phone="+1-555-0101",
            emergency_contact_relation="Spouse",
            doctor_name="Dr. Sarah Johnson",
            doctor_phone="+1-555-0200",
            has_pacemaker=False,
            has_implants=True,
            is_diabetic=True,
            is_cardiac_patient=True,
            is_epileptic=False,
            is_asthmatic=False,
        )
        db.add(profile1)
        db.flush()

        qr1 = models.QRCode(user_id=patient1.id, qr_token=str(uuid.uuid4()))
        db.add(qr1)

        # Demo Patient 2 - Jane Smith (epilepsy, asthma, psychiatric meds)
        patient2 = models.User(
            name="Jane Smith",
            email="jane.smith@demo.com",
            password_hash=hash_password("demo1234"),
            role="patient",
        )
        db.add(patient2)
        db.flush()

        profile2 = models.MedicalProfile(
            user_id=patient2.id,
            blood_group="AB-",
            date_of_birth="1990-03-22",
            allergies="Latex, Codeine (causes respiratory distress), NSAIDs",
            current_medications="Levetiracetam 500mg (twice daily), Salbutamol inhaler (PRN), Sertraline 100mg (morning), Montelukast 10mg (nightly)",
            chronic_conditions="Epilepsy (generalized tonic-clonic seizures), Asthma (moderate persistent), Major Depressive Disorder",
            surgical_history="Tonsillectomy - 2005",
            immunization_records="COVID-19 (Moderna, 2021, booster 2022), HPV Vaccine (complete series 2007), MMR (childhood), Varicella (childhood)",
            psychiatric_medications="Sertraline 100mg daily (SSRI for depression), Clonazepam 0.5mg PRN (for breakthrough anxiety only)",
            emergency_contact_name="Robert Smith",
            emergency_contact_phone="+1-555-0102",
            emergency_contact_relation="Brother",
            doctor_name="Dr. Michael Chen",
            doctor_phone="+1-555-0201",
            has_pacemaker=False,
            has_implants=False,
            is_diabetic=False,
            is_cardiac_patient=False,
            is_epileptic=True,
            is_asthmatic=True,
        )
        db.add(profile2)
        db.flush()

        qr2 = models.QRCode(user_id=patient2.id, qr_token=str(uuid.uuid4()))
        db.add(qr2)

        db.commit()
        print("[SUCCESS] Demo data seeded successfully!")
        print(f"   Patient 1: john.doe@demo.com / demo1234 (QR: {qr1.qr_token})")
        print(f"   Patient 2: jane.smith@demo.com / demo1234 (QR: {qr2.qr_token})")

    except Exception as e:
        print(f"[ERROR] Seeding error: {e}")
        db.rollback()
    finally:
        db.close()


# Seed on startup

if __name__ == "__main__":
    import uvicorn
    seed_database() 
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
