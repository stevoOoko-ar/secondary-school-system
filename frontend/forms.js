import { appState, pageMeta } from "./state.js";
import { apiRequest } from "./api.js";
import * as utils from "./utils.js";

export const formDefinitions = {
  student: {
    title: "Add student", fields: [
      { name: "admissionNumber", label: "Admission number", required: true },
      { name: "firstName", label: "First name", required: true },
      { name: "lastName", label: "Last name", required: true },
      { name: "dateOfBirth", label: "Date of birth", type: "date", required: true },
      { name: "gender", label: "Gender", type: "select", required: true, options: [["male", "Male"], ["female", "Female"]] },
      { name: "nationalId", label: "National ID (7-15 digits)", pattern: "[0-9]{7,15}", maxlength: 15 },
      { name: "kemisNumber", label: "KEMIS number" },
      { name: "boarderStatus", label: "Boarder status", type: "select", required: true, value: "Day", options: [["Boarder", "Boarder"], ["Day", "Day"], ["Commuter", "Commuter"]] },
      { name: "bloodGroup", label: "Blood group", type: "select", options: [["A+", "A+"], ["A-", "A-"], ["B+", "B+"], ["B-", "B-"], ["AB+", "AB+"], ["AB-", "AB-"], ["O+", "O+"], ["O-", "O-"]] },
      { name: "homeCounty", label: "Home county" },
      { name: "homeSubcounty", label: "Home subcounty" },
      { name: "address", label: "Home address", type: "textarea", full: true },
      { name: "phoneNumber", label: "Phone number", type: "tel" },
      { name: "email", label: "Email address", type: "email" }
    ]
  },
  "student-edit": {
    title: "Edit student record", fields: [
      { name: "admissionNumber", label: "Admission number", readonly: true },
      { name: "firstName", label: "First name", required: true },
      { name: "lastName", label: "Last name", required: true },
      { name: "dateOfBirth", label: "Date of birth", type: "date", required: true },
      { name: "gender", label: "Gender", type: "select", required: true, options: [["male", "Male"], ["female", "Female"]] },
      { name: "nationalId", label: "National ID (7-15 digits)", pattern: "[0-9]{7,15}", maxlength: 15 },
      { name: "kemisNumber", label: "KEMIS number" },
      { name: "boarderStatus", label: "Boarder status", type: "select", required: true, options: [["Boarder", "Boarder"], ["Day", "Day"], ["Commuter", "Commuter"]] },
      { name: "bloodGroup", label: "Blood group", type: "select", options: [["A+", "A+"], ["A-", "A-"], ["B+", "B+"], ["B-", "B-"], ["AB+", "AB+"], ["AB-", "AB-"], ["O+", "O+"], ["O-", "O-"]] },
      { name: "homeCounty", label: "Home county" },
      { name: "homeSubcounty", label: "Home subcounty" },
      { name: "address", label: "Home address", type: "textarea", full: true },
      { name: "phoneNumber", label: "Phone number", type: "tel" },
      { name: "email", label: "Email address", type: "email" }
    ]
  },
  "student-status": {
    title: "Update student status",
    fields: [{ name: "status", label: "Student status", type: "select", required: true, options: [["Active", "Active"], ["Transfered", "Transferred"], ["Graduated", "Graduated"], ["Withdrawn", "Withdrawn"]] }]
  },
  "student-profile": {
    title: "Student profile", fields: [
      { name: "admissionNumber", label: "Admission number", readonly: true, full: true },
      { name: "firstName", label: "First name", readonly: true },
      { name: "lastName", label: "Last name", readonly: true },
      { name: "medicalNotes", label: "Medical notes", type: "textarea", full: true }
    ]
  },
  transfer: {
    title: "Transfer student", fields: [
      { name: "classId", label: "New class", type: "select", required: true, options: () => appState.store.classes.map(item => [item.id, `Form ${item.formLevel} · ${item.streamName}`]) }
    ]
  },
  guardian: {
    title: "Add guardian", fields: [
      { name: "firstName", label: "First name", required: true },
      { name: "lastName", label: "Last name", required: true },
      { name: "phoneNumber", label: "Phone number", required: true, pattern: "\\d{10}", maxlength: 10 },
      { name: "email", label: "Email address", type: "email" }
    ]
  },
  teacher: {
    title: "Add teacher", fields: [
      { name: "employeeNumber", label: "Employee number", required: true },
      { name: "tsNumber", label: "TSC number", required: true, maxlength: 30 },
      { name: "qualification", label: "Primary qualification", required: true, maxlength: 150 },
      { name: "firstName", label: "First name", required: true },
      { name: "lastName", label: "Last name", required: true },
      { name: "email", label: "Email address", type: "email" },
      { name: "phoneNumber", label: "Phone number", pattern: "\\d{10}", maxlength: 10 },
      { name: "employmentDate", label: "Employment date", type: "date", required: true }
    ]
  },
  schoolClass: {
    title: "Add class", fields: [
      { name: "formLevel", label: "Form level", type: "select", required: true, options: [[1, "Form 1"], [2, "Form 2"], [3, "Form 3"], [4, "Form 4"]] },
      { name: "streamName", label: "Stream name", required: true }
    ]
  },
  enrollment: {
    title: "Enroll student", fields: [
      { name: "studentId", label: "Student", type: "select", required: true, options: () => appState.store.students.filter(student => student.status === "Active").map(item => [item.id, `${item.firstName} ${item.lastName} · ${item.admissionNumber}`]) },
      { name: "classId", label: "Class", type: "select", required: true, options: () => appState.store.classes.map(item => [item.id, `Form ${item.formLevel} · ${item.streamName}`]) },
      { name: "academicYear", label: "Academic year", type: "number", min: 2026, max: 2036, value: appState.currentYear },
      { name: "term", label: "Term", type: "select", required: true, options: [[1, "Term 1"], [2, "Term 2"], [3, "Term 3"]] }
    ]
  },
  subject: {
    title: "Add subject", fields: [
      { name: "subjectCode", label: "Subject code", required: true, maxlength: 10 },
      { name: "subjectName", label: "Subject name", required: true }
    ]
  },
  "teacher-subject": {
    title: "Assign subject to teacher", fields: [
      { name: "teacherId", label: "Teacher", type: "select", required: true, options: () => appState.store.teachers.filter(item => item.isActive).map(item => [item.id, `${item.firstName} ${item.lastName} · ${item.employeeNumber}`]) },
      { name: "subjectId", label: "Subject", type: "select", required: true, options: () => appState.store.subjects.map(item => [item.id, `${item.subjectCode} · ${item.subjectName}`]) }
    ]
  },
  "teacher-qualification": {
    title: "Record teacher qualification", fields: [
      { name: "teacherId", label: "Teacher", type: "select", required: true, options: () => appState.store.teachers.map(item => [item.id, `${item.firstName} ${item.lastName} · ${item.employeeNumber}`]) },
      { name: "qualification", label: "Qualification", required: true, maxlength: 150 },
      { name: "subjectId", label: "Related subject (optional)", type: "select", options: () => appState.store.subjects.map(item => [item.id, `${item.subjectCode} · ${item.subjectName}`]) },
      { name: "awardingInstitution", label: "Awarding institution", maxlength: 150 },
      { name: "obtainedDate", label: "Date obtained", type: "date" }
    ]
  },
  "class-subject": {
    title: "Assign subject to a class", fields: [
      { name: "classId", label: "Class", type: "select", required: true, options: () => appState.store.classes.map(item => [item.id, `Form ${item.formLevel} · ${item.streamName}`]) },
      { name: "subjectId", label: "Subject", type: "select", required: true, options: () => appState.store.subjects.map(item => [item.id, `${item.subjectCode} · ${item.subjectName}`]) },
      { name: "teacherId", label: "Assigned teacher", type: "select", required: true, options: () => appState.store.teachers.filter(item => item.isActive).map(item => [item.id, `${item.firstName} ${item.lastName}`]) },
      { name: "academicYear", label: "Academic year", type: "number", min: 2026, max: 2036, value: appState.currentYear },
      { name: "term", label: "Term", type: "select", required: true, options: [[1, "Term 1"], [2, "Term 2"], [3, "Term 3"]] },
      { name: "weeklyPeriods", label: "Weekly periods", type: "number", min: 0, value: 0, required: true }
    ]
  },
  "class-teacher": {
    title: "Assign form teacher", fields: [
      { name: "classId", label: "Class", type: "select", required: true, options: () => appState.store.classes.map(item => [item.id, `Form ${item.formLevel} · ${item.streamName}`]) },
      { name: "teacherId", label: "Teacher", type: "select", required: true, options: () => appState.store.teachers.filter(item => item.isActive).map(item => [item.id, `${item.firstName} ${item.lastName}`]) },
      { name: "academicYear", label: "Academic year", type: "number", min: 2026, max: 2036, value: appState.currentYear },
      { name: "term", label: "Term", type: "select", required: true, options: [[1, "Term 1"], [2, "Term 2"], [3, "Term 3"]] }
    ]
  },
  "guardian-link": {
    title: "Link guardian to student", fields: [
      { name: "studentId", label: "Student", type: "select", required: true, options: () => appState.store.students.map(item => [item.id, `${item.firstName} ${item.lastName} · ${item.admissionNumber}`]) },
      { name: "guardianId", label: "Guardian", type: "select", required: true, options: () => appState.store.guardians.map(item => [item.id, `${item.firstName} ${item.lastName} · ${item.phoneNumber}`]) },
      { name: "relationship", label: "Relationship", required: true },
      { name: "isPrimary", label: "Primary contact", type: "select", required: true, options: [["true", "Yes"], ["false", "No"]] },
      { name: "communicationPreference", label: "Preferred contact method", type: "select", required: true, value: "SMS", options: [["SMS", "SMS"], ["Email", "Email"], ["Both", "SMS and Email"]] },
      { name: "resultsNotificationsOptIn", label: "Opt in to examination results notifications", type: "select", required: true, value: "false", options: [["false", "No"], ["true", "Yes"]] }
    ]
  },
  attendance: {
    title: "Record attendance", fields: [
      { name: "classId", label: "Class", type: "select", required: true, options: () => appState.store.classes.map(item => [item.id, `Form ${item.formLevel} · ${item.streamName}`]) },
      { name: "studentId", label: "Student", type: "select", required: true, options: () => appState.store.students.filter(student => student.status === "Active").map(item => [item.id, `${item.firstName} ${item.lastName} · ${item.admissionNumber}`]) },
      { name: "attendanceDate", label: "Attendance date", type: "date", required: true, value: new Date().toISOString().slice(0, 10) },
      { name: "academicYear", label: "Academic year", type: "number", min: 2026, max: 2036, value: appState.currentYear, required: true },
      { name: "term", label: "Term", type: "select", required: true, options: [[1, "Term 1"], [2, "Term 2"], [3, "Term 3"]] },
      { name: "periodNumber", label: "Period (0 = daily)", type: "number", min: 0, value: 0 },
      { name: "status", label: "Status", type: "select", required: true, options: [["Present", "Present"], ["Absent", "Absent"], ["Late", "Late"], ["Excused", "Excused"]] },
      { name: "absenceReason", label: "Absence reason (optional)", type: "textarea", full: true }
    ]
  },
  "attendance-sheet": {
    title: "Create class attendance sheet", fields: [
      { name: "classId", label: "Class", type: "select", required: true, options: () => appState.store.classes.map(item => [item.id, `Form ${item.formLevel} · ${item.streamName}`]) },
      { name: "academicYear", label: "Academic year", type: "number", min: 2026, max: 2036, value: appState.currentYear },
      { name: "term", label: "Term", type: "select", required: true, options: [[1, "Term 1"], [2, "Term 2"], [3, "Term 3"]] },
      { name: "attendanceDate", label: "Attendance date", type: "date", required: true, value: new Date().toISOString().slice(0, 10) },
      { name: "periodNumber", label: "Period (0 = daily)", type: "number", min: 0, value: 0 }
    ]
  },
  "attendance-report": {
    title: "Monthly class attendance report", fields: [
      { name: "classId", label: "Class", type: "select", required: true, options: () => appState.store.classes.map(item => [item.id, `Form ${item.formLevel} · ${item.streamName}`]) },
      { name: "academicYear", label: "Academic year", type: "number", min: 2026, max: 2036, value: appState.currentYear },
      { name: "term", label: "Term", type: "select", required: true, options: [[1, "Term 1"], [2, "Term 2"], [3, "Term 3"]] },
      { name: "month", label: "Month", type: "select", required: true, options: Array.from({ length: 12 }, (_, index) => [index + 1, new Date(2000, index).toLocaleString("en", { month: "long" })]) }
    ]
  },
  "term-attendance-report": {
    title: "Term attendance report", fields: [
      { name: "classId", label: "Class", type: "select", required: true, options: () => appState.store.classes.map(item => [item.id, `Form ${item.formLevel} · ${item.streamName}`]) },
      { name: "academicYear", label: "Academic year", type: "number", min: 2026, max: 2036, value: appState.currentYear, required: true },
      { name: "term", label: "Term", type: "select", required: true, options: [[1, "Term 1"], [2, "Term 2"], [3, "Term 3"]] }
    ]
  },
  "conduct-grade": {
    title: "Record term conduct grade", fields: [
      { name: "studentId", label: "Student", type: "select", required: true, options: () => {
        const eligibleStudentIds = new Set(appState.store.enrollments
          .filter(enrollment => appState.store.classTeachers.some(assignment =>
            assignment.isFormTeacher &&
            assignment.classId === enrollment.classId &&
            assignment.academicYear === enrollment.academicYear &&
            assignment.term === enrollment.term
          ))
          .map(enrollment => enrollment.studentId));
        return appState.store.students
          .filter(student => student.status === "Active" && eligibleStudentIds.has(student.id))
          .map(item => [item.id, `${item.firstName} ${item.lastName} · ${item.admissionNumber}`]);
      } },
      { name: "academicYear", label: "Academic year", type: "number", min: 2026, max: 2036, value: appState.currentYear, required: true },
      { name: "term", label: "Term", type: "select", required: true, options: [[1, "Term 1"], [2, "Term 2"], [3, "Term 3"]] },
      { name: "grade", label: "Conduct grade", type: "select", required: true, options: [["A", "A"], ["B", "B"], ["C", "C"], ["D", "D"], ["E", "E"]] },
      { name: "remarks", label: "Remarks (optional)", type: "textarea", full: true }
    ]
  },
  examination: {
    title: "Create examination", fields: [
      { name: "examName", label: "Examination name", required: true, maxlength: 100 },
      { name: "examType", label: "Examination type", type: "select", required: true, options: [["Mid-Term", "Mid-Term"], ["Term-End", "Term-End"], ["Mock-1", "Mock-1"], ["Mock-2", "Mock-2"], ["KCSE", "KCSE"]] },
      { name: "academicYear", label: "Academic year", type: "number", min: 2026, max: 2036, value: appState.currentYear },
      { name: "term", label: "Term", type: "select", required: true, options: [[1, "Term 1"], [2, "Term 2"], [3, "Term 3"]] },
      { name: "startDate", label: "Start date", type: "date", required: true },
      { name: "endDate", label: "End date", type: "date", required: true }
    ]
  },
  result: {
    title: "Record examination marks", fields: [
      { name: "studentId", label: "Student", type: "select", required: true, options: () => appState.store.students.map(item => [item.id, `${item.firstName} ${item.lastName} · ${item.admissionNumber}`]) },
      { name: "subjectId", label: "Subject", type: "select", required: true, options: () => appState.store.subjects.map(item => [item.id, `${item.subjectCode} · ${item.subjectName}`]) },
      { name: "examinationId", label: "Examination", type: "select", required: true, options: () => appState.store.examinations.map(item => [item.id, `${item.examName} · ${item.academicYear} T${item.term}`]) },
      { name: "caScore", label: "CA score", type: "number", min: 0, step: "0.01", required: true },
      { name: "caMaximum", label: "CA maximum", type: "number", min: 0.01, step: "0.01", value: 40, required: true },
      { name: "examScore", label: "Exam score", type: "number", min: 0, step: "0.01", required: true },
      { name: "examMaximum", label: "Exam maximum", type: "number", min: 0.01, step: "0.01", value: 60, required: true },
      { name: "testScore", label: "Additional test score (optional)", type: "number", min: 0, step: "0.01" },
      { name: "testMaximum", label: "Additional test maximum (optional)", type: "number", min: 0.01, step: "0.01" }
    ]
  },
  "update-result": {
    title: "Update marks", fields: [
      { name: "resultId", label: "Result", type: "select", required: true, options: () => appState.store.results.filter(item => !appState.store.resultComponents.some(component => component.resultId === item.id)).map(item => [item.id, `${utils.studentName(item.studentId)} · ${utils.subjectName(item.subjectId)} · ${item.marks}%`]) },
      { name: "marks", label: "New marks (%)", type: "number", min: 0, max: 100, step: "0.01", required: true }
    ]
  },
  "grading-scale": {
    title: "Add grading rule", fields: [
      { name: "scaleName", label: "Scale name", required: true, maxlength: 80, value: "Default" },
      { name: "minimumScore", label: "Minimum score", type: "number", min: 0, max: 100, step: "0.01", required: true },
      { name: "maximumScore", label: "Maximum score", type: "number", min: 0, max: 100, step: "0.01", required: true },
      { name: "grade", label: "Grade", required: true, maxlength: 20 },
      { name: "remark", label: "Remark", required: true, maxlength: 250 }
    ]
  },
  "update-grading-scale": {
    title: "Update grading rule", fields: [
      { name: "scaleName", label: "Scale name", required: true, maxlength: 80 },
      { name: "minimumScore", label: "Minimum score", type: "number", min: 0, max: 100, step: "0.01", required: true },
      { name: "maximumScore", label: "Maximum score", type: "number", min: 0, max: 100, step: "0.01", required: true },
      { name: "grade", label: "Grade", required: true, maxlength: 20 },
      { name: "remark", label: "Remark", required: true, maxlength: 250 }
    ]
  },
  "fee-structure": {
    title: "Create fee structure", fields: [
      { name: "academicYear", label: "Academic year", type: "number", min: 2026, max: 2036, value: appState.currentYear },
      { name: "term", label: "Term", type: "select", required: true, options: [[1, "Term 1"], [2, "Term 2"], [3, "Term 3"]] },
      { name: "name", label: "Fee name", required: true, maxlength: 100 },
      { name: "boarderFee", label: "Boarder fee (KES)", type: "number", min: 0, step: "0.01", required: true },
      { name: "dayFee", label: "Day / commuter fee (KES)", type: "number", min: 0, step: "0.01", required: true }
    ]
  },
  "fee-assessment": {
    title: "Assess fee", fields: [
      { name: "studentId", label: "Student", type: "select", required: true, options: () => appState.store.students.map(item => [item.id, `${item.firstName} ${item.lastName} · ${item.admissionNumber} · ${item.boarderStatus || "Day"}`]) },
      { name: "feeStructureId", label: "Fee structure", type: "select", required: true, options: () => appState.store.feeStructures.map(item => [item.id, `${item.name} · ${item.academicYear} T${item.term} · Boarder ${utils.formatCurrency(item.boarderFee)} / Day ${utils.formatCurrency(item.dayFee)}`]) },
      { name: "amountDue", label: "Manual fee override (optional, KES)", type: "number", min: 0, step: "0.01" },
      { name: "bursaryAmount", label: "Bursary amount (KES)", type: "number", min: 0, step: "0.01", value: 0, required: true },
      { name: "bursaryType", label: "Bursary type", type: "select", options: [["Government", "Government"], ["Private", "Private"], ["Challenge", "Challenge"], ["Talent", "Talent"]] },
      { name: "sponsorName", label: "Sponsor name (optional)", maxlength: 150 }
    ]
  },
  payment: {
    title: "Record payment", fields: [
      { name: "assessmentId", label: "Student assessment", type: "select", required: true, options: () => appState.store.feeAssessments.filter(item => utils.feeBalance(item) > 0).map(item => [item.id, `${utils.studentName(item.studentId)} · Balance ${utils.formatCurrency(utils.feeBalance(item))}`]) },
      { name: "amount", label: "Payment amount (KES)", type: "number", min: 0.01, step: "0.01", required: true },
      { name: "paymentMethod", label: "Payment method", type: "select", required: true, options: [["M-Pesa", "M-Pesa"], ["Bank transfer", "Bank transfer"], ["Cash", "Cash"], ["Other", "Other"]] },
      { name: "reference", label: "Reference (optional)" },
      { name: "mpesaReceiptNumber", label: "M-Pesa receipt number (optional)", maxlength: 100 }
    ]
  }
};

let openFormName = "";
let attendanceSheetRows = [];
let attendanceSheetReady = false;
let attendanceReportReady = false;

export function openForm(name, options = {}) {
  const definition = formDefinitions[name];
  if (!definition) return;
  openFormName = name;
  attendanceSheetRows = [];
  attendanceSheetReady = false;
  attendanceReportReady = false;
  document.getElementById("modal-title").textContent = options.title || definition.title;
  document.getElementById("modal-eyebrow").textContent = pageMeta[appState.currentPage][2];
  document.getElementById("form-fields").innerHTML = definition.fields.map(fieldMarkup).join("");
  document.getElementById("form-error").textContent = "";
  const form = document.getElementById("record-form");
  form.dataset.editId = options.editId || "";
  const submitButton = document.querySelector(".modal-actions .button-primary");
  submitButton.disabled = false;
  submitButton.hidden = false;
  document.querySelector(".modal-actions .button-quiet").textContent = "Cancel";
  if (name === "result") {
    const missing = [];
    if (!appState.store.students.length) missing.push("students");
    if (!appState.store.subjects.length) missing.push("subjects");
    if (!appState.store.examinations.length) missing.push("examinations");
    if (!appState.store.gradingScales.length) missing.push("grading rules");
    if (missing.length) {
      document.getElementById("form-error").textContent =
        `Cannot record marks until ${missing.join(", ")} are available. Add the missing records first.`;
      submitButton.disabled = true;
    }
  }
  if (options.values) {
    for (const [key, value] of Object.entries(options.values)) {
      const control = form.elements.namedItem(key);
      if (control) control.value = String(value ?? "");
    }
  }
  document.querySelector(".modal-actions .button-primary").textContent = options.submitLabel || "Save record";
  if (name === "attendance-sheet") {
    document.querySelector(".modal-actions .button-primary").textContent = "Load class sheet";
  }
  document.getElementById("modal-backdrop").hidden = false;
  const first = document.querySelector("#form-fields input, #form-fields select");
  first?.focus();
}

export function closeForm() {
  document.getElementById("modal-backdrop").hidden = true;
  document.getElementById("record-form").reset();
  openFormName = "";
}

export function fieldMarkup(field) {
  const options = typeof field.options === "function" ? field.options() : field.options;
  const required = field.required ? " required" : "";
  const value = field.value !== undefined ? ` value="${utils.escapeHtml(field.value)}"` : "";
  const min = field.min !== undefined ? ` min="${field.min}"` : "";
  const max = field.max !== undefined ? ` max="${field.max}"` : "";
  const step = field.step ? ` step="${field.step}"` : "";
  const pattern = field.pattern ? ` pattern="${field.pattern}"` : "";
  const maxlength = field.maxlength ? ` maxlength="${field.maxlength}"` : "";
  const readonly = field.readonly ? " readonly" : "";
  const fieldId = `field-${field.name}`;
  const id = `id="${fieldId}"`;
  let control;

  if (field.type === "select") {
    const selectOptions = Array.isArray(options) ? options : [];
    const placeholder = selectOptions.length
      ? `Select ${field.label.toLowerCase()}`
      : `No ${field.label.toLowerCase()}s available`;
    control = `<select ${id} name="${utils.escapeHtml(field.name)}"${required}${selectOptions.length ? "" : " disabled"}><option value=""${field.value === undefined ? " selected" : ""}>${utils.escapeHtml(placeholder)}</option>${selectOptions.map(([key, label]) => `<option value="${utils.escapeHtml(key)}"${String(field.value) === String(key) ? " selected" : ""}>${utils.escapeHtml(label)}</option>`).join("")}</select>`;
  } else if (field.type === "textarea") {
    control = `<textarea ${id} name="${utils.escapeHtml(field.name)}"${required}${readonly}></textarea>`;
  } else {
    control = `<input ${id} name="${utils.escapeHtml(field.name)}" type="${utils.escapeHtml(field.type || "text")}"${required}${value}${min}${max}${step}${pattern}${maxlength}${readonly}>`;
  }

  const full = field.full ? " full" : "";
  return `<div class="field${full}"><label for="${fieldId}">${utils.escapeHtml(field.label)}</label>${control}</div>`;
}

function nextId(collection) {
  return appState.store[collection].reduce((maximum, item) => Math.max(maximum, Number(item.id) || 0), 0) + 1;
}

function formValues(form) {
  return Object.fromEntries(new FormData(form).entries());
}

function addRecord(collection, values) {
  appState.store[collection].push({ id: nextId(collection), ...values });
}

export async function handleFormSubmit(event, refreshDataCallback, notifyCallback) {
  event.preventDefault();
  const form = event.currentTarget;
  const values = formValues(form);
  const errorHost = document.getElementById("form-error");
  let method = "POST";
  let path;
  let body = values;

  if (openFormName === "attendance-sheet") {
    if (attendanceSheetReady) {
      const records = attendanceSheetRows.map(student => ({
        studentId: student.studentId,
        status: values[`attendanceStatus_${student.studentId}`]
      }));
      try {
        await apiRequest("/api/attendance/sheet", {
          method: "POST",
          body: {
            classId: values.classId,
            academicYear: values.academicYear,
            term: values.term,
            attendanceDate: values.attendanceDate,
            periodNumber: values.periodNumber || 0,
            records: records.map(record => ({
              ...record,
              absenceReason: values[`attendanceReason_${record.studentId}`] || ""
            }))
          }
        });
        await refreshDataCallback();
        closeForm();
        notifyCallback("Class attendance sheet saved.");
      } catch (error) {
        errorHost.textContent = error.message || "Unable to save the attendance sheet.";
      }
      return;
    }

    const query = new URLSearchParams({
      classId: values.classId,
      academicYear: values.academicYear,
      term: values.term,
      attendanceDate: values.attendanceDate,
      periodNumber: values.periodNumber || "0"
    });
    try {
      attendanceSheetRows = await apiRequest(`/api/attendance/sheet?${query}`);
      if (!attendanceSheetRows.length) {
        errorHost.textContent = "No students are enrolled in the selected class, year, and term.";
        return;
      }
      const statuses = ["Present", "Absent", "Late", "Excused"];
      const rows = attendanceSheetRows.map(student => {
        const options = [
          `<option value=""${student.status ? "" : " selected"} disabled>Choose status</option>`,
          ...statuses.map(status => `<option value="${status}"${student.status === status ? " selected" : ""}>${status}</option>`)
        ].join("");
        return `<div class="field full"><label for="attendanceStatus_${student.studentId}">${utils.escapeHtml(student.firstName)} ${utils.escapeHtml(student.lastName)} · ${utils.escapeHtml(student.admissionNumber)}</label><select id="attendanceStatus_${student.studentId}" name="attendanceStatus_${student.studentId}" required>${options}</select><label for="attendanceReason_${student.studentId}">Absence reason (optional)</label><input id="attendanceReason_${student.studentId}" name="attendanceReason_${student.studentId}" value="${utils.escapeHtml(student.absenceReason || "")}"></div>`;
      }).join("");
      document.getElementById("form-fields").insertAdjacentHTML(
        "beforeend",
        `<div class="field full"><strong>Students on the class sheet</strong></div>${rows}`
      );
      attendanceSheetReady = true;
      document.querySelector(".modal-actions .button-primary").textContent = "Save attendance sheet";
      errorHost.textContent = "";
    } catch (error) {
      errorHost.textContent = error.message || "Unable to load the class attendance sheet.";
    }
    return;
  }

  if (openFormName === "term-attendance-report") {
    if (attendanceReportReady) {
      closeForm();
      return;
    }
    const query = new URLSearchParams({
      classId: values.classId,
      academicYear: values.academicYear,
      term: values.term
    });
    try {
      const rows = await apiRequest(`/api/attendance/reports/term?${query}`);
      const report = rows.length ? `
        <div class="table-wrap attendance-report-table"><table>
          <thead><tr><th>Student</th><th>Recorded</th><th>Present</th><th>Late</th><th>Absent</th><th>Excused</th><th>Rate</th></tr></thead>
          <tbody>${rows.map(row => `<tr><td>${utils.escapeHtml(row.firstName)} ${utils.escapeHtml(row.lastName)} · ${utils.escapeHtml(row.admissionNumber)}</td><td>${row.recordedDays}</td><td>${row.presentDays}</td><td>${row.lateDays}</td><td>${row.absentDays}</td><td>${row.excusedDays}</td><td>${row.attendanceRate == null ? "—" : `${Number(row.attendanceRate).toFixed(2)}%`}</td></tr>`).join("")}</tbody>
        </table></div>` : `<p class="muted-label">No students are enrolled in the selected class, year, and term.</p>`;
      document.getElementById("form-fields").insertAdjacentHTML("beforeend", report);
      attendanceReportReady = true;
      document.querySelector(".modal-actions .button-primary").textContent = "Done";
      errorHost.textContent = "";
    } catch (error) {
      errorHost.textContent = error.message || "Unable to generate the term attendance report.";
    }
    return;
  }

  if (openFormName === "attendance-report") {
    if (attendanceReportReady) {
      closeForm();
      return;
    }
    const query = new URLSearchParams({
      classId: values.classId,
      academicYear: values.academicYear,
      term: values.term,
      month: values.month
    });
    try {
      const rows = await apiRequest(`/api/attendance/reports/monthly?${query}`);
      const report = rows.length ? `
        <div class="table-wrap attendance-report-table"><table>
          <thead><tr><th>Student</th><th>Recorded</th><th>Present</th><th>Late</th><th>Absent</th><th>Excused</th><th>Rate</th></tr></thead>
          <tbody>${rows.map(row => `<tr><td>${utils.escapeHtml(row.firstName)} ${utils.escapeHtml(row.lastName)} · ${utils.escapeHtml(row.admissionNumber)}</td><td>${row.recordedDays}</td><td>${row.presentDays}</td><td>${row.lateDays}</td><td>${row.absentDays}</td><td>${row.excusedDays}</td><td>${row.attendanceRate == null ? "—" : `${Number(row.attendanceRate).toFixed(2)}%`}</td></tr>`).join("")}</tbody>
        </table></div>` : `<p class="muted-label">No students are enrolled in the selected class, year, and term.</p>`;
      document.getElementById("form-fields").insertAdjacentHTML("beforeend", report);
      attendanceReportReady = true;
      document.querySelector(".modal-actions .button-primary").textContent = "Done";
      errorHost.textContent = "";
    } catch (error) {
      errorHost.textContent = error.message || "Unable to generate the attendance report.";
    }
    return;
  }

  if (openFormName === "student") path = "/api/students";
  else if (openFormName === "guardian") path = "/api/guardians";
  else if (openFormName === "teacher") path = "/api/teachers";
  else if (openFormName === "teacher-qualification") path = "/api/teacher-qualifications";
  else if (openFormName === "student-edit") {
    method = "PUT";
    path = `/api/students/${form.dataset.editId}`;
  } else if (openFormName === "student-status") {
    method = "PATCH";
    path = `/api/students/${form.dataset.editId}/status`;
  } else if (openFormName === "student-profile") {
    method = "PUT";
    path = `/api/students/${form.dataset.editId}/profile`;
  } else if (openFormName === "schoolClass") path = "/api/classes";
  else if (openFormName === "enrollment") path = "/api/enrollments";
  else if (openFormName === "transfer") {
    method = "PUT";
    path = `/api/enrollments/${form.dataset.editId}`;
  } else if (openFormName === "subject") path = "/api/subjects";
  else if (openFormName === "teacher-subject") path = "/api/teacher-subjects";
  else if (openFormName === "class-subject") path = "/api/class-subjects";
  else if (openFormName === "class-teacher") path = "/api/class-teachers";
  else if (openFormName === "guardian-link") {
    path = "/api/guardian-links";
    body = {
      ...values,
      isPrimary: values.isPrimary === "true",
      resultsNotificationsOptIn: values.resultsNotificationsOptIn === "true"
    };
  } else if (openFormName === "attendance") path = "/api/attendance";
  else if (openFormName === "conduct-grade") path = "/api/conduct-grades";
  else if (openFormName === "examination") path = "/api/examinations";
  else if (openFormName === "result") {
    path = "/api/results";
    body = {
      studentId: values.studentId,
      subjectId: values.subjectId,
      examinationId: values.examinationId,
      components: [
        { componentType: "CA", label: "Continuous assessment", score: values.caScore, maximumScore: values.caMaximum },
        { componentType: "Exam", label: "Final examination", score: values.examScore, maximumScore: values.examMaximum },
        ...(values.testScore || values.testMaximum ? [
          { componentType: "Test", label: "Additional test", score: values.testScore, maximumScore: values.testMaximum }
        ] : [])
      ]
    };
  }
  else if (openFormName === "update-result") {
    method = "PUT";
    path = `/api/results/${values.resultId}`;
  } else if (openFormName === "grading-scale") path = "/api/grading-scales";
  else if (openFormName === "update-grading-scale") {
    method = "PUT";
    path = `/api/grading-scales/${form.dataset.editId}`;
  } else if (openFormName === "fee-structure") path = "/api/fee-structures";
  else if (openFormName === "fee-assessment") path = "/api/fee-assessments";
  else if (openFormName === "payment") path = "/api/payments";
  else {
    errorHost.textContent = "This form is not connected to a backend action.";
    return;
  }

  if (openFormName === "student") {
    body = { ...values, admissionNumber: values.admissionNumber.trim() };
  } else if (openFormName === "student-edit") {
    body = {
      firstName: values.firstName,
      lastName: values.lastName,
      dateOfBirth: values.dateOfBirth,
      gender: values.gender,
      address: values.address,
      phoneNumber: values.phoneNumber,
      email: values.email,
      nationalId: values.nationalId,
      kemisNumber: values.kemisNumber,
      boarderStatus: values.boarderStatus,
      bloodGroup: values.bloodGroup,
      homeCounty: values.homeCounty,
      homeSubcounty: values.homeSubcounty
    };
  } else if (openFormName === "student-status") {
    body = { status: values.status };
  } else if (openFormName === "student-profile") {
    body = { medicalNotes: values.medicalNotes };
  } else if (openFormName === "transfer") {
    body = { classId: values.classId };
  } else if (openFormName === "attendance") {
    body = {
      studentId: values.studentId,
      classId: values.classId,
      attendanceDate: values.attendanceDate,
      periodNumber: values.periodNumber || 0,
      status: values.status,
      absenceReason: values.absenceReason,
      academicYear: values.academicYear,
      term: values.term
    };
  } else if (openFormName === "update-result") {
    body = { marks: values.marks };
  }

  try {
    await apiRequest(path, { method, body });
    await refreshDataCallback();
    closeForm();
    notifyCallback("Changes saved to the school database.");
  } catch (error) {
    errorHost.textContent = error.message || "Unable to save this record.";
  }
}

