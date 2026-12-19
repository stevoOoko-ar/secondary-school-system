import { appState } from "./state.js";

export function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, character => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[character]);
}

export function initials(firstName, lastName) {
  return `${firstName?.[0] || ""}${lastName?.[0] || ""}`.toUpperCase();
}

export function studentName(id) {
  const student = appState.store.students.find(item => item.id === Number(id));
  return student ? `${student.firstName} ${student.lastName}` : "Unknown student";
}

export function teacherName(id) {
  const teacher = appState.store.teachers.find(item => item.id === Number(id));
  return teacher ? `${teacher.firstName} ${teacher.lastName}` : "Unknown teacher";
}

export function className(id) {
  const schoolClass = appState.store.classes.find(item => item.id === Number(id));
  return schoolClass ? `Form ${schoolClass.formLevel} · ${schoolClass.streamName}` : "Unassigned";
}

export function subjectName(id) {
  const subject = appState.store.subjects.find(item => item.id === Number(id));
  return subject ? subject.subjectName : "Unknown subject";
}

export function examinationName(id) {
  const exam = appState.store.examinations.find(item => item.id === Number(id));
  return exam ? exam.examName : "Unknown examination";
}

export function formatCurrency(value) {
  return new Intl.NumberFormat("en-KE", { style: "currency", currency: "KES", maximumFractionDigits: 2 }).format(Number(value) || 0);
}

export function currentEnrollment(studentId) {
  return appState.store.enrollments.find(item => item.studentId === Number(studentId) && item.academicYear === appState.currentYear);
}

export function feeBalance(assessment) {
  const paid = appState.store.payments.filter(payment => payment.assessmentId === assessment.id)
    .reduce((total, payment) => total + Number(payment.amount), 0);
  return Number(assessment.amountDue) - Number(assessment.bursaryAmount || 0) - paid;
}


export function capitalize(value) {
  return value ? value[0].toUpperCase() + value.slice(1) : "";
}

export function personCell(firstName, lastName, detail) {
  return `<div class="primary-cell"><span class="person-avatar">${escapeHtml(initials(firstName, lastName))}</span><span>${escapeHtml(firstName)} ${escapeHtml(lastName)}${detail ? `<span class="secondary-cell">${escapeHtml(detail)}</span>` : ""}</span></div>`;
}

export function statusBadge(status) {
  const kind = String(status).toLowerCase().replace(/\s+/g, "-");
  return `<span class="status ${escapeHtml(kind)}">${escapeHtml(status)}</span>`;
}

export function getGrade(mark) {
  const value = Number(mark);
  const thresholds = [[80, "A"], [75, "A-"], [70, "B+"], [65, "B"], [60, "B-"], [55, "C+"], [50, "C"], [45, "C-"], [40, "D+"], [35, "D"], [30, "D-"], [0, "E"]];
  return thresholds.find(([minimum]) => value >= minimum)?.[1] || "E";
}

