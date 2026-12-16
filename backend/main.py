from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func
from io import BytesIO
import re

from openpyxl import load_workbook

from database.database import engine, Base, get_db
from database import models


# ==========================================
# CREATE DATABASE TABLES
# ==========================================

Base.metadata.create_all(bind=engine)


# ==========================================
# FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="Intelligent Faculty Workload-Based Timetable System",
    version="1.0.0"
)


# ==========================================
# CORS
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5174",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# HOME
# ==========================================

@app.get("/")
def home():
    return {
        "message": "Intelligent Timetable System Backend is running"
    }


# ==========================================
# HEALTH CHECK
# ==========================================

@app.get("/api/health")
def health_check():
    return {
        "status": "success",
        "backend": "FastAPI",
        "system": "Timetable Generation System"
    }


# ==========================================
# FACULTY API
# ==========================================

@app.get("/api/faculty")
def get_faculty(db: Session = Depends(get_db)):

    faculty = (
        db.query(models.Faculty)
        .order_by(models.Faculty.name)
        .all()
    )

    return [
        {
            "id": item.id,
            "name": item.name,
            "facultyId": item.faculty_id,
            "email": item.email,
            "designation": item.designation,
            "maxHours": item.max_hours,
            "department": item.department,
        }
        for item in faculty
    ]


# ==========================================
# ADD FACULTY
# ==========================================

@app.post("/api/faculty")
def add_faculty(
    faculty_data: dict,
    db: Session = Depends(get_db)
):

    faculty_id = faculty_data.get("facultyId")

    if not faculty_id:
        raise HTTPException(
            status_code=400,
            detail="Faculty ID is required"
        )

    existing_faculty = (
        db.query(models.Faculty)
        .filter(
            models.Faculty.faculty_id == faculty_id
        )
        .first()
    )

    if existing_faculty:
        raise HTTPException(
            status_code=400,
            detail="Faculty ID already exists"
        )

    new_faculty = models.Faculty(
        name=faculty_data["name"],
        faculty_id=faculty_id,
        email=faculty_data.get("email"),
        designation=faculty_data.get("designation"),
        max_hours=float(
            faculty_data.get("maxHours", 0)
        ),
        department=faculty_data.get(
            "department",
            "Data Science"
        ),
    )

    db.add(new_faculty)
    db.commit()
    db.refresh(new_faculty)

    return {
        "message": "Faculty added successfully",
        "faculty": {
            "id": new_faculty.id,
            "name": new_faculty.name,
            "facultyId": new_faculty.faculty_id,
            "email": new_faculty.email,
            "designation": new_faculty.designation,
            "maxHours": new_faculty.max_hours,
            "department": new_faculty.department,
        }
    }


# ==========================================
# DELETE FACULTY
# ==========================================

@app.delete("/api/faculty/{faculty_id}")
def delete_faculty(
    faculty_id: int,
    db: Session = Depends(get_db)
):

    faculty = (
        db.query(models.Faculty)
        .filter(
            models.Faculty.id == faculty_id
        )
        .first()
    )

    if not faculty:
        raise HTTPException(
            status_code=404,
            detail="Faculty not found"
        )

    db.delete(faculty)
    db.commit()

    return {
        "message": "Faculty deleted successfully"
    }


# ==========================================
# CLASSES API
# ==========================================

@app.get("/api/classes")
def get_classes(
    db: Session = Depends(get_db)
):

    classes = (
        db.query(models.Class)
        .order_by(
            models.Class.year,
            models.Class.division
        )
        .all()
    )

    return [
        {
            "id": item.id,
            "year": item.year,
            "division": item.division,
            "department": item.department,
            "semester": item.semester,
            "status": item.status,

            # Convenient display name
            "className": (
                f"{item.year} "
                f"{item.department} "
                f"{item.division}"
            ),
        }
        for item in classes
    ]


# ==========================================
# BATCHES API
# ==========================================

@app.get("/api/batches")
def get_batches(
    db: Session = Depends(get_db)
):

    batches = (
        db.query(models.Batch)
        .order_by(models.Batch.name)
        .all()
    )

    return [
        {
            "id": item.id,
            "name": item.name,
            "className": item.class_name,
            "status": item.status,
        }
        for item in batches
    ]


# ==========================================
# SUBJECTS API
# ==========================================

@app.get("/api/subjects")
def get_subjects(
    db: Session = Depends(get_db)
):

    subjects = (
        db.query(models.Subject)
        .order_by(models.Subject.code)
        .all()
    )

    return [
        {
            "id": item.id,
            "code": item.code,
            "name": item.name,
            "subjectType": item.subject_type,
            "weeklySessions": item.weekly_sessions,
            "durationMinutes": item.duration_minutes,
            "department": item.department,

            # Useful for timetable UI
            "isLab": (
                item.subject_type.lower()
                in ["practical", "lab"]
            ),
        }
        for item in subjects
    ]


# ==========================================
# ROOMS API
# ==========================================

@app.get("/api/rooms")
def get_rooms(
    db: Session = Depends(get_db)
):

    rooms = (
        db.query(models.Room)
        .order_by(models.Room.name)
        .all()
    )

    return [
        {
            "id": item.id,
            "name": item.name,
            "roomType": item.room_type,
            "capacity": item.capacity,
            "status": item.status,
        }
        for item in rooms
    ]


# ==========================================
# WORKING DAYS API
# ==========================================

@app.get("/api/working-days")
def get_working_days(
    db: Session = Depends(get_db)
):

    days = (
        db.query(models.WorkingDay)
        .all()
    )

    return [
        {
            "id": item.id,
            "day": item.day,
            "isWorking": item.is_working,
        }
        for item in days
    ]


# ==========================================
# TIME SLOTS API
# ==========================================

@app.get("/api/time-slots")
def get_time_slots(
    db: Session = Depends(get_db)
):

    slots = (
        db.query(models.TimeSlot)
        .order_by(models.TimeSlot.slot_number)
        .all()
    )

    return [
        {
            "id": item.id,
            "slotNumber": item.slot_number,
            "startTime": item.start_time,
            "endTime": item.end_time,
            "durationMinutes": item.duration_minutes,
            "isBreak": item.is_break,
            "breakType": item.break_type,
        }
        for item in slots
    ]


# ==========================================
# TIMETABLE API
# ==========================================

@app.get("/api/timetable")
def get_timetable(
    db: Session = Depends(get_db)
):

    timetable = (
        db.query(models.Timetable)
        .all()
    )

    # Proper day order
    day_order = {
        "Monday": 1,
        "Tuesday": 2,
        "Wednesday": 3,
        "Thursday": 4,
        "Friday": 5,
        "Saturday": 6,
    }

    timetable.sort(
        key=lambda x: (
            day_order.get(x.day, 99),
            x.time_slot
        )
    )

    return [
        {
            "id": item.id,

            "day": item.day,

            # Main field
            "timeSlot": item.time_slot,

            # Compatibility with existing React code
            "time": item.time_slot,

            "className": item.class_name,

            "batchName": (
                item.batch_name
                if item.batch_name
                else "ALL"
            ),

            "subject": item.subject,

            "faculty": item.faculty,

            "room": item.room,

            "durationMinutes": item.duration_minutes,

            # Useful for UI
            "isLab": item.duration_minutes >= 100,
        }
        for item in timetable
    ]


# ==========================================
# TIMETABLE BY CLASS
# ==========================================

@app.get("/api/timetable/{class_name}")
def get_class_timetable(
    class_name: str,
    db: Session = Depends(get_db)
):

    timetable = (
        db.query(models.Timetable)
        .filter(
            models.Timetable.class_name
            == class_name
        )
        .all()
    )

    if not timetable:
        return []

    day_order = {
        "Monday": 1,
        "Tuesday": 2,
        "Wednesday": 3,
        "Thursday": 4,
        "Friday": 5,
        "Saturday": 6,
    }

    timetable.sort(
        key=lambda x: (
            day_order.get(x.day, 99),
            x.time_slot
        )
    )

    return [
        {
            "id": item.id,
            "day": item.day,
            "timeSlot": item.time_slot,
            "time": item.time_slot,
            "className": item.class_name,
            "batchName": (
                item.batch_name
                if item.batch_name
                else "ALL"
            ),
            "subject": item.subject,
            "faculty": item.faculty,
            "room": item.room,
            "durationMinutes": item.duration_minutes,
            "isLab": item.duration_minutes >= 100,
        }
        for item in timetable
    ]


# ==========================================
# WORKLOAD API
# ==========================================

@app.get("/api/workload")
def get_workload(
    db: Session = Depends(get_db)
):

    faculty = (
        db.query(models.Faculty)
        .order_by(models.Faculty.name)
        .all()
    )

    result = []

    for item in faculty:

        entries = (
            db.query(models.Timetable)
            .filter(
                models.Timetable.faculty
                == item.name
            )
            .all()
        )

        total_minutes = sum(
            entry.duration_minutes
            for entry in entries
        )

        used_hours = round(
            total_minutes / 60,
            2
        )

        max_hours = item.max_hours

        result.append(
            {
                "id": item.id,
                "facultyId": item.faculty_id,
                "name": item.name,
                "maxHours": max_hours,
                "usedHours": used_hours,
                "remainingHours": round(
                    max_hours - used_hours,
                    2
                ),
                "utilizationPercent": (
                    round(
                        (used_hours / max_hours) * 100,
                        1
                    )
                    if max_hours > 0
                    else 0
                ),
            }
        )

    return result


# ==========================================
# GENERATE TIMETABLE
# ==========================================

@app.post("/api/generate-timetable")
def generate_timetable():

    try:

        # Import here so the generator is loaded
        # only when this API is called.
        from timetable_generator import (
            generate_ty_timetable
        )

        result = generate_ty_timetable()

        return {
            "status": "success",
            "message": "TY Data Science A timetable generated successfully",
            "result": result,
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )


# ==========================================
# VALIDATE TIMETABLE
# ==========================================

@app.get("/api/validate-timetable")
def validate_timetable():

    try:

        from validate_timetable import (
            validate_timetable
        )

        result = validate_timetable()

        return {
            "status": "success",
            "message": "Timetable validation completed",
            "result": result,
        }

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

# ==========================================
# FACULTY LOAD DISTRIBUTION IMPORT
# Source workbook: Load Distribution (1).xlsx
# Default sheet: DS+FY
# ==========================================

def _clean_excel_text(value):
    if value is None:
        return None
    text = str(value).replace("\r", " ").replace("\n", " ")
    text = re.sub(r"\s+", " ", text).strip()
    return text or None


def _number_from_excel(value, default=0.0):
    """Read numeric Excel values, including cells like '6 (DS+Chem Th)'."""
    if value is None or value == "":
        return default
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"-?\d+(?:\.\d+)?", str(value).replace(",", ""))
    return float(match.group(0)) if match else default


@app.post("/api/import/faculty-load")
async def import_faculty_load(
    file: UploadFile = File(...),
    sheet_name: str = Query(default="DS+FY"),
    db: Session = Depends(get_db),
):
    """Import faculty workload rows from the selected Excel sheet.

    The default DS+FY sheet is used because it contains FY, SY and TY
    assignments. Rows with blank faculty cells inherit the last faculty,
    matching the grouped layout of the official workbook.
    """
    filename = (file.filename or "").lower()
    if not filename.endswith((".xlsx", ".xlsm")):
        raise HTTPException(status_code=400, detail="Please upload an .xlsx Excel workbook")

    try:
        content = await file.read()
        workbook = load_workbook(BytesIO(content), data_only=True, read_only=True)
    except Exception as error:
        raise HTTPException(status_code=400, detail=f"Could not read Excel workbook: {error}")

    if sheet_name not in workbook.sheetnames:
        raise HTTPException(
            status_code=400,
            detail=f"Sheet '{sheet_name}' not found. Available sheets: {', '.join(workbook.sheetnames)}",
        )

    worksheet = workbook[sheet_name]

    # Find the header row instead of assuming a fixed row number.
    header_row_number = None
    for row_number, row in enumerate(worksheet.iter_rows(values_only=True), start=1):
        labels = [_clean_excel_text(value) for value in row]
        if labels and any(label and label.lower() == "sl. no." for label in labels):
            header_row_number = row_number
            break

    if header_row_number is None:
        raise HTTPException(status_code=400, detail="Could not find the 'Sl. No.' header row")

    # Workbook layout columns (zero-based): A:N.
    academic_year = None
    term = None
    for row in worksheet.iter_rows(min_row=1, max_row=header_row_number, values_only=True):
        for index, value in enumerate(row):
            label = _clean_excel_text(value)
            if label and "ACADEMIC YEAR" in label.upper():
                for candidate in row[index + 1:]:
                    if _clean_excel_text(candidate):
                        academic_year = _clean_excel_text(candidate)
                        break
            if label and label.upper() == "TERM":
                for candidate in row[index + 1:]:
                    if _clean_excel_text(candidate):
                        term = _clean_excel_text(candidate)
                        break

    imported_rows = []
    current_faculty_name = None
    current_designation = None

    for row in worksheet.iter_rows(min_row=header_row_number + 1, values_only=True):
        values = list(row) + [None] * max(0, 14 - len(row))
        serial_value = values[0]
        faculty_value = _clean_excel_text(values[1])
        designation_value = _clean_excel_text(values[2])
        course_code = _clean_excel_text(values[3])
        course_name = _clean_excel_text(values[4])

        # Stop at the summary row.
        if serial_value is not None and str(serial_value).strip().lower() == "total":
            break

        # Carry faculty name/designation down for continuation course rows.
        if faculty_value:
            current_faculty_name = faculty_value
            current_designation = designation_value

        # Ignore blank and non-course rows.
        if not course_name or not current_faculty_name:
            continue

        theory_hours = _number_from_excel(values[9], 0)
        practical_hours = _number_from_excel(values[10], 0)
        total_hours = _number_from_excel(values[11], theory_hours + practical_hours)

        own_load = _number_from_excel(values[12], None) if values[12] is not None else None
        other_load = _number_from_excel(values[13], None) if values[13] is not None else None

        imported_rows.append({
            "academic_year": academic_year,
            "term": term,
            "source_sheet": sheet_name,
            "serial_number": int(serial_value) if isinstance(serial_value, (int, float)) else None,
            "faculty_name": current_faculty_name,
            "designation": current_designation,
            "course_code": course_code,
            "course_name": course_name,
            "course_offered_to_department": _clean_excel_text(values[5]),
            "class_name": _clean_excel_text(values[6]),
            "division": _clean_excel_text(values[7]),
            "semester": _clean_excel_text(values[8]),
            "theory_hours": theory_hours,
            "practical_tutorial_hours": practical_hours,
            "total_hours": total_hours,
            "own_department_load": own_load,
            "other_department_load": other_load,
        })

    if not imported_rows:
        raise HTTPException(status_code=400, detail="No faculty workload records were found in this sheet")

    try:
        # Replace only records imported from this same sheet. Other sheets
        # and all existing timetable/faculty data remain untouched.
        db.query(models.FacultyLoad).filter(
            models.FacultyLoad.source_sheet == sheet_name
        ).delete(synchronize_session=False)

        for record in imported_rows:
            db.add(models.FacultyLoad(**record))

        db.commit()
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Could not save faculty workload: {error}")
    finally:
        workbook.close()

    return {
        "status": "success",
        "message": f"Imported {len(imported_rows)} faculty workload records from '{sheet_name}'",
        "academicYear": academic_year,
        "term": term,
        "sheet": sheet_name,
        "recordsImported": len(imported_rows),
    }


@app.get("/api/faculty-load")
def get_faculty_load(
    sheet_name: str | None = Query(default="DS+FY"),
    faculty_name: str | None = Query(default=None),
    class_name: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """Retrieve imported workload records with optional filters."""
    query = db.query(models.FacultyLoad)

    if sheet_name:
        query = query.filter(models.FacultyLoad.source_sheet == sheet_name)
    if faculty_name:
        query = query.filter(models.FacultyLoad.faculty_name.ilike(f"%{faculty_name}%"))
    if class_name:
        query = query.filter(models.FacultyLoad.class_name.ilike(f"%{class_name}%"))

    records = query.order_by(
        models.FacultyLoad.faculty_name,
        models.FacultyLoad.class_name,
        models.FacultyLoad.course_name,
    ).all()

    return [
        {
            "id": item.id,
            "academicYear": item.academic_year,
            "term": item.term,
            "sourceSheet": item.source_sheet,
            "serialNumber": item.serial_number,
            "facultyName": item.faculty_name,
            "designation": item.designation,
            "courseCode": item.course_code,
            "courseName": item.course_name,
            "courseOfferedToDepartment": item.course_offered_to_department,
            "className": item.class_name,
            "division": item.division,
            "semester": item.semester,
            "theoryHours": item.theory_hours,
            "practicalTutorialHours": item.practical_tutorial_hours,
            "totalHours": item.total_hours,
            "ownDepartmentLoad": item.own_department_load,
            "otherDepartmentLoad": item.other_department_load,
        }
        for item in records
    ]

