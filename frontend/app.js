import { appState, pageMeta } from "./state.js";
import { apiRequest, setSyncStatus } from "./api.js";
import * as utils from "./utils.js";
import {
  tableDefinitions,
  renderTable,
  renderPage,
  renderEnrollmentBreakdown,
  renderYearSummary
} from "./pages.js";
import { openForm, closeForm, handleFormSubmit } from "./forms.js";

let toastTimer;

async function loadApplication(user) {
  appState.store = await apiRequest("/api/bootstrap");
  setSyncStatus("connected");
  appState.currentUser = user;
  appState.currentYear = Number(appState.store.currentAcademicYear) || new Date().getFullYear();
  document.getElementById("academic-year").textContent = appState.currentYear;
  document.getElementById("footer-year").textContent = appState.currentYear;
  document.getElementById("profile-name").textContent = user.display_name;
  document.getElementById("profile-initials").textContent = user.display_name
    .split(/\s+/).slice(0, 2).map(part => part[0] || "").join("").toUpperCase();
  document.getElementById("login-screen").hidden = true;
  document.getElementById("app").hidden = false;
  renderCurrentPage();
}

async function refreshData() {
  appState.store = await apiRequest("/api/bootstrap");
  appState.currentYear = Number(appState.store.currentAcademicYear) || new Date().getFullYear();
  document.getElementById("academic-year").textContent = appState.currentYear;
  document.getElementById("footer-year").textContent = appState.currentYear;
  renderCurrentPage();
}

function renderCurrentPage() {
  renderPage();
  if (appState.currentPage === "reports") {
    updateReportConsent();
    updateEnrollmentBreakdown();
  }
}

function showLogin(message = "") {
  appState.accessToken = null;
  appState.currentUser = null;
  appState.store = null;
  appState.currentPage = "overview";
  appState.currentQuery = "";
  document.getElementById("app").hidden = true;
  document.getElementById("login-screen").hidden = false;
  document.getElementById("login-error").textContent = message;
}

function setPage(page) {
  if (!pageMeta[page]) return;
  appState.currentPage = page;
  appState.currentQuery = "";
  document.querySelectorAll(".nav-item[data-page]").forEach(button => button.classList.toggle("active", button.dataset.page === page));
  document.getElementById("global-search").value = "";
  document.getElementById("sidebar").classList.remove("open");
  renderCurrentPage();
}

function notify(message) {
  const toast = document.getElementById("toast");
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 2600);
}

async function openStudentContacts(student) {
  const modal = document.getElementById("modal-backdrop");
  document.getElementById("modal-eyebrow").textContent = "Student contacts";
  document.getElementById("modal-title").textContent = `${student.firstName} ${student.lastName}`;
  document.getElementById("form-fields").innerHTML =
    "<p class=\"muted-label\">Loading contacts…</p>";
  document.getElementById("form-error").textContent = "";
  document.querySelector(".modal-actions .button-primary").hidden = true;
  const closeButton = document.querySelector(".modal-actions .button-quiet");
  closeButton.textContent = "Close";
  modal.hidden = false;
  closeButton.focus();

  try {
    const contacts = await apiRequest(`/api/students/${student.id}/contacts`);
    const content = contacts.length
      ? `<div class="field full"><div class="table-wrap"><table><thead><tr><th>Guardian</th><th>Relationship</th><th>Phone</th><th>Email</th><th>Preferred contact</th><th>Results notifications</th></tr></thead><tbody>${contacts.map(contact => `<tr><td>${utils.escapeHtml(contact.firstName)} ${utils.escapeHtml(contact.lastName)}${contact.isPrimary ? " · Primary" : ""}</td><td>${utils.escapeHtml(contact.relationship)}</td><td>${utils.escapeHtml(contact.phoneNumber)}</td><td>${utils.escapeHtml(contact.email || "—")}</td><td>${utils.escapeHtml(contact.communicationPreference)}</td><td><button class="row-action" type="button" data-action="toggle-results-opt-in" data-student-id="${student.id}" data-guardian-id="${contact.guardianId}" data-opted-in="${contact.resultsNotificationsOptIn}">${contact.resultsNotificationsOptIn ? "Opted in · Disable" : "Opt in"}</button></td></tr>`).join("")}</tbody></table></div></div>`
      : "<p class=\"muted-label\">No guardians are linked to this student yet.</p>";
    document.getElementById("form-fields").innerHTML = content;
  } catch (error) {
    document.getElementById("form-fields").innerHTML = "";
    document.getElementById("form-error").textContent =
      error.message || "Unable to load the student's contacts.";
  }
}

function exportStudents() {
  const rows = [["Admission number", "First name", "Last name", "Date of birth", "Gender", "National ID", "KEMIS number", "Boarder status", "Blood group", "Home county", "Home subcounty", "Status"]];
  appState.store.students.forEach(student => rows.push([student.admissionNumber, student.firstName, student.lastName, student.dateOfBirth, student.gender, student.nationalId, student.kemisNumber, student.boarderStatus, student.bloodGroup, student.homeCounty, student.homeSubcounty, student.status]));
  downloadCsv(rows, "students.csv");
  notify("Student CSV exported.");
}

function downloadCsv(rows, filename) {
  const csv = "\uFEFF" + rows.map(row => row.map(value => {
    const text = String(value ?? "");
    const safeText = /^[\t\r\n ]*[=+\-@]/.test(text) ? `'${text}` : text;
    return `"${safeText.replace(/"/g, '""')}"`;
  }).join(",")).join("\r\n");
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  link.download = filename;
  link.click();
  URL.revokeObjectURL(link.href);
}

function schoolIdentityWarning(data) {
  if (!data.schoolName || !data.tscNumber) {
    notify("Export created. Configure SCHOOL_NAME and SCHOOL_TSC_NUMBER to complete school details.");
    return true;
  }
  return false;
}

async function exportEmisFormA() {
  try {
    const report = await apiRequest(`/api/reports/emis-form-a?academicYear=${appState.currentYear}`);
    downloadCsv([[
      "School Name", "TSC No.", "Staff Count", "Total Students",
      "Male Students", "Female Students", "Boarders", "Day Students",
      "Commuters", "Average Class Size", "Infrastructure Details"
    ], [
      report.schoolName, report.tscNumber, report.staffCount,
      report.totalStudents, report.maleStudents, report.femaleStudents,
      report.boarderStudents, report.dayStudents, report.commuterStudents,
      report.averageClassSize, report.infrastructureDetails
    ]], `emis-form-a-${report.academicYear}.csv`);
    if (!schoolIdentityWarning(report)) notify("EMIS Form A CSV exported.");
  } catch (error) {
    notify(error.message || "Unable to export EMIS Form A.");
  }
}

async function exportKcseEntryList() {
  try {
    const report = await apiRequest(`/api/reports/kcse-entry-list?academicYear=${appState.currentYear}`);
    const candidates = report.candidates;
    const rows = [[
      "School Name", "TSC No.", "Exam Year", "Admission Number",
      "First Name", "Last Name", "Date of Birth", "Gender", "National ID",
      "KEMIS Number", "Form", "Stream"
    ]];
    candidates.forEach(candidate => rows.push([
      candidate.schoolName, candidate.tscNumber, candidate.academicYear,
      candidate.admissionNumber, candidate.firstName, candidate.lastName,
      candidate.dateOfBirth, candidate.gender, candidate.nationalId,
      candidate.kemisNumber, candidate.formLevel, candidate.streamName
    ]));
    downloadCsv(rows, `kcse-entry-list-${report.academicYear}.csv`);
    if (!schoolIdentityWarning(report)) {
      notify(candidates.length
        ? `${candidates.length} KCSE candidate${candidates.length === 1 ? "" : "s"} exported.`
        : `No Form 4 candidates found for ${report.academicYear}; an empty list was exported.`);
    }
  } catch (error) {
    notify(error.message || "Unable to export the KCSE entry list.");
  }
}

function getStudentTermReport() {
  const studentId = Number(document.getElementById("report-student").value);
  const examinationId = Number(document.getElementById("report-examination").value);
  const student = appState.store.students.find(item => item.id === studentId);
  const examination = appState.store.examinations.find(item => item.id === examinationId);
  if (!student || !examination) {
    notify("Select a student and examination first.");
    return null;
  }

  const enrollment = appState.store.enrollments
    .filter(item => item.studentId === studentId
      && item.academicYear === examination.academicYear
      && item.term <= examination.term)
    .sort((left, right) => right.term - left.term)[0];
  const assignedSubjectIds = enrollment
    ? appState.store.classSubjects
      .filter(item => item.classId === enrollment.classId
        && item.academicYear === examination.academicYear
        && item.term <= examination.term)
      .map(item => item.subjectId)
    : [];
  const results = appState.store.results.filter(item =>
    item.studentId === studentId && item.examinationId === examinationId
  );
  const subjectIds = new Set([...assignedSubjectIds, ...results.map(item => item.subjectId)]);
  const subjects = [...subjectIds]
    .map(subjectId => {
      const subject = appState.store.subjects.find(item => item.id === subjectId);
      if (!subject) return null;
      const result = results.find(item => item.subjectId === subjectId);
      return { subjectName: subject.subjectName, result };
    })
    .filter(Boolean)
    .sort((left, right) => left.subjectName.localeCompare(right.subjectName));
  if (!subjects.length) {
    notify("No assigned or recorded subjects were found for this examination.");
    return null;
  }

  const recordedResults = subjects.filter(item => item.result).map(item => item.result);
  const totalMarks = recordedResults.reduce((sum, item) => sum + Number(item.marks), 0);
  const position = recordedResults.find(item =>
    item.classPosition != null || item.formPosition != null
  );
  return {
    student,
    examination,
    className: enrollment ? utils.className(enrollment.classId) : "Unassigned",
    subjects,
    recordedCount: recordedResults.length,
    totalMarks,
    average: recordedResults.length ? totalMarks / recordedResults.length : null,
    classPosition: position?.classPosition,
    formPosition: position?.formPosition,
  };
}

function exportStudentTermReport() {
  const report = getStudentTermReport();
  if (!report) return;
  const rows = [[
    "Student", "Admission Number", "Class", "Examination",
    "Academic Year", "Term", "Subject", "Mark", "Grade", "Remark", "Status"
  ]];
  report.subjects.forEach(subject => {
    const result = subject.result;
    rows.push([
      `${report.student.firstName} ${report.student.lastName}`,
      report.student.admissionNumber,
      report.className,
      report.examination.examName,
      report.examination.academicYear,
      report.examination.term,
      subject.subjectName,
      result ? result.marks : "",
      result?.grade || "",
      result?.remark || "",
      result ? "Recorded" : "Pending",
    ]);
  });
  downloadCsv(
    rows,
    `student-report-${report.student.id}-${report.examination.academicYear}-term-${report.examination.term}.csv`
  );
  notify(`Student report exported (${report.recordedCount}/${report.subjects.length} subjects recorded).`);
}

function printStudentTermReport() {
  const report = getStudentTermReport();
  if (!report) return;
  const rows = report.subjects.map((subject, index) => {
    const result = subject.result;
    return `<tr><td>${index + 1}</td><td>${utils.escapeHtml(subject.subjectName)}</td><td>${result ? Number(result.marks).toFixed(2) : "—"}</td><td>${utils.escapeHtml(result?.grade || "—")}</td><td>${utils.escapeHtml(result?.remark || (result ? "" : "Pending"))}</td></tr>`;
  }).join("");
  const popup = window.open("", "_blank");
  if (!popup) {
    notify("Allow pop-ups to print or save the student report as PDF.");
    return;
  }

  popup.document.write(`<!doctype html>
    <html lang="en"><head><meta charset="utf-8"><title>Student Term Report</title>
    <style>
      body { color: #17231c; font: 14px Arial, sans-serif; margin: 32px auto; max-width: 900px; padding: 0 24px; }
      h1 { margin-bottom: 4px; text-align: center; }
      .subtitle { color: #526057; margin: 0 0 24px; text-align: center; }
      .details { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 24px; margin-bottom: 20px; }
      .details strong { display: inline-block; min-width: 125px; }
      table { border-collapse: collapse; width: 100%; }
      th, td { border: 1px solid #87938a; padding: 8px; text-align: left; }
      th { background: #edf2ee; }
      .summary { display: flex; flex-wrap: wrap; gap: 24px; margin-top: 18px; }
      @media print { body { margin: 0; max-width: none; padding: 0; } }
    </style></head><body>
    <h1>Student Term Report</h1>
    <p class="subtitle">${utils.escapeHtml(report.examination.examName)}</p>
    <div class="details">
      <div><strong>Student</strong>${utils.escapeHtml(report.student.firstName)} ${utils.escapeHtml(report.student.lastName)}</div>
      <div><strong>Admission No.</strong>${utils.escapeHtml(report.student.admissionNumber)}</div>
      <div><strong>Class</strong>${utils.escapeHtml(report.className)}</div>
      <div><strong>Academic year</strong>${report.examination.academicYear}</div>
      <div><strong>Term</strong>${report.examination.term}</div>
      <div><strong>Subjects recorded</strong>${report.recordedCount} of ${report.subjects.length}</div>
    </div>
    <table><thead><tr><th>No.</th><th>Subject</th><th>Mark (%)</th><th>Grade</th><th>Remark</th></tr></thead><tbody>${rows}</tbody></table>
    <div class="summary">
      <span><strong>Total marks recorded:</strong> ${report.totalMarks.toFixed(2)}</span>
      <span><strong>Average (recorded subjects):</strong> ${report.average === null ? "—" : `${report.average.toFixed(2)}%`}</span>
      <span><strong>Class position:</strong> ${report.classPosition || "—"}</span>
      <span><strong>Form position:</strong> ${report.formPosition || "—"}</span>
    </div></body></html>`);
  popup.document.close();
  popup.focus();
  window.setTimeout(() => popup.print(), 250);
}

function updateReportConsent() {
  const studentId = Number(document.getElementById("report-student")?.value);
  const examinationId = Number(document.getElementById("report-examination")?.value);
  const status = document.getElementById("report-consent-status");
  const sendButton = document.querySelector('[data-action="send-student-results"]');
  if (!status || !sendButton) return;

  if (!studentId) {
    status.textContent = "Select a student to check guardian consent.";
    status.dataset.state = "neutral";
    sendButton.disabled = true;
    return;
  }

  const linked = appState.store.guardianLinks.filter(link => link.studentId === studentId);
  const optedIn = linked.filter(link => link.resultsNotificationsOptIn);
  if (!linked.length) {
    status.textContent = "No guardians linked. Add contacts under Students → Contacts.";
    status.dataset.state = "blocked";
  } else if (!optedIn.length) {
    status.textContent = `No consent (0 of ${linked.length}); manage it under Students → Contacts.`;
    status.dataset.state = "blocked";
  } else {
    const smsCount = optedIn.filter(link =>
      ["SMS", "Both"].includes(link.communicationPreference)
    ).length;
    const emailCount = optedIn.filter(link =>
      ["Email", "Both"].includes(link.communicationPreference)
    ).length;
    status.textContent = `${optedIn.length} of ${linked.length} opted in · ${smsCount} SMS · ${emailCount} email`;
    status.dataset.state = "ready";
  }
  sendButton.disabled = !examinationId || !optedIn.length;
}

function updateEnrollmentBreakdown() {
  const groupSelect = document.getElementById("report-breakdown-group");
  const yearSelect = document.getElementById("report-breakdown-year");
  const filterInput = document.getElementById("report-breakdown-filter");
  const body = document.getElementById("report-breakdown-body");
  const description = document.getElementById("report-breakdown-description");
  if (!groupSelect || !yearSelect || !filterInput || !body || !description) return;

  const groupBy = groupSelect.value;
  yearSelect.disabled = groupBy !== "class" || !yearSelect.value;
  description.textContent = groupBy === "class"
    ? `Unique student enrollments by class in ${yearSelect.value || "the selected year"}.`
    : "Student counts grouped by status across all records.";
  body.innerHTML = renderEnrollmentBreakdown(
    groupBy,
    yearSelect.value,
    filterInput.value
  );
}

function updateYearSummary() {
  const yearSelect = document.getElementById("report-summary-year");
  const summary = document.getElementById("report-year-summary");
  if (yearSelect && summary) {
    summary.innerHTML = renderYearSummary(Number(yearSelect.value));
  }
}

async function sendStudentTermResults() {
  const report = getStudentTermReport();
  if (!report) return;
  const optedIn = appState.store.guardianLinks.filter(link =>
    link.studentId === report.student.id && link.resultsNotificationsOptIn
  );
  if (!optedIn.length) {
    notify("No guardian has opted in to receive examination results.");
    return;
  }
  const emailCount = optedIn.filter(link =>
    ["Email", "Both"].includes(link.communicationPreference)
  ).length;
  const smsCount = optedIn.filter(link =>
    ["SMS", "Both"].includes(link.communicationPreference)
  ).length;
  if (!window.confirm(
    `Send ${report.examination.examName} results for ${report.student.firstName} ${report.student.lastName} to ${optedIn.length} opted-in guardian(s)? This will send ${smsCount} SMS summary(s) and ${emailCount} email PDF attachment(s).`
  )) return;

  const sendButton = document.querySelector('[data-action="send-student-results"]');
  if (sendButton) sendButton.disabled = true;
  try {
    const response = await apiRequest(
      `/api/students/${report.student.id}/examinations/${report.examination.id}/send-results`,
      { method: "POST", body: {} }
    );
    const failures = response.deliveries.filter(item => item.status === "failed");
    if (failures.length) {
      window.alert(
        `${response.message}\n${failures.map(item =>
          `${item.guardianName} (${item.channel}): ${item.message}`
        ).join("\n")}`
      );
    } else {
      notify(response.message);
    }
  } catch (error) {
    notify(error.message || "Unable to send examination results.");
  } finally {
    if (sendButton) sendButton.disabled = false;
  }
}

async function handleClick(event) {
  const pageButton = event.target.closest("[data-page]");
  if (pageButton) { setPage(pageButton.dataset.page); return; }
  const openButton = event.target.closest("[data-open-form]");
  if (openButton) { openForm(openButton.dataset.openForm); return; }
  const actionButton = event.target.closest("[data-action]");
  if (!actionButton) return;
  const { action, id } = actionButton.dataset;
  if (action === "close-modal") closeForm();
  if (action === "toggle-sidebar") document.getElementById("sidebar").classList.toggle("open");
  if (action === "logout") {
    try { await apiRequest("/api/auth/logout", { method: "POST" }); showLogin(); }
    catch (error) { showLogin(error.message || "Signed out."); }
    return;
  }
  if (action === "student-status") {
    const student = appState.store.students.find(item => item.id === Number(id));
    if (student) openForm("student-status", { title: `Update ${student.firstName}'s status`, values: { status: student.status }, editId: id });
  }
  if (action === "teacher-toggle") {
    const teacher = appState.store.teachers.find(item => item.id === Number(id));
    if (teacher) {
      try { await apiRequest(`/api/teachers/${teacher.id}/status`, { method: "PATCH", body: { isActive: !teacher.isActive } }); await refreshData(); notify("Teacher status updated."); }
      catch (error) { notify(error.message || "Unable to update teacher status."); }
    }
  }
  if (action === "student-profile") {
    const student = appState.store.students.find(item => item.id === Number(id));
    if (student) openForm("student-profile", { title: `${student.firstName} ${student.lastName} · Profile`, values: student, editId: id });
  }
  if (action === "student-contacts") {
    const student = appState.store.students.find(item => item.id === Number(id));
    if (student) await openStudentContacts(student);
  }
  if (action === "toggle-results-opt-in") {
    const studentId = Number(actionButton.dataset.studentId);
    const student = appState.store.students.find(item => item.id === studentId);
    try {
      await apiRequest(
        `/api/guardian-links/${studentId}/${actionButton.dataset.guardianId}`,
        {
          method: "PATCH",
          body: { resultsNotificationsOptIn: actionButton.dataset.optedIn !== "true" }
        }
      );
      await refreshData();
      if (student) await openStudentContacts(student);
      notify("Results notification permission updated.");
    } catch (error) {
      notify(error.message || "Unable to update results notification permission.");
    }
  }
  if (action === "student-edit") {
    const student = appState.store.students.find(item => item.id === Number(id));
    if (student) openForm("student-edit", { values: student, editId: id });
  }
  if (action === "transfer") {
    const enrollment = appState.store.enrollments.find(item => item.id === Number(id));
    if (enrollment) openForm("transfer", { title: `Transfer ${utils.studentName(enrollment.studentId)}`, values: enrollment, editId: id });
  }
  if (action === "pay-assessment") openForm("payment", { values: { assessmentId: id } });
  if (action === "unassign-subject") {
    try { await apiRequest(`/api/teacher-subjects/${actionButton.dataset.teacherId}/${actionButton.dataset.subjectId}`, { method: "DELETE" }); await refreshData(); notify("Teacher removed from subject."); }
    catch (error) { notify(error.message || "Unable to remove the subject assignment."); }
  }
  if (action === "edit-grading-scale") {
    const rule = appState.store.gradingScales.find(item => item.id === Number(id));
    if (rule) openForm("update-grading-scale", { values: rule, editId: id });
  }
  if (action === "delete-grading-scale") {
    if (!window.confirm("Remove this grading rule? Existing results will retain their saved grade and remark.")) return;
    try {
      await apiRequest(`/api/grading-scales/${id}`, { method: "DELETE" });
      await refreshData();
      notify("Grading rule removed.");
    } catch (error) {
      notify(error.message || "Unable to remove the grading rule.");
    }
  }
  if (action === "export-students") exportStudents();
  if (action === "export-emis") await exportEmisFormA();
  if (action === "export-kcse-entry") await exportKcseEntryList();
  if (action === "export-student-report") exportStudentTermReport();
  if (action === "print-student-report") printStudentTermReport();
  if (action === "send-student-results") await sendStudentTermResults();
}

function handleSearch(event) {
  if (event.target.id === "report-breakdown-filter") {
    updateEnrollmentBreakdown();
    return;
  }
  if (event.target.id === "global-search") {
    const query = event.target.value.trim();
    if (["students", "teachers", "guardians"].includes(appState.currentPage)) {
      const tableSearch = document.getElementById("table-search");
      if (tableSearch) {
        tableSearch.value = query;
        appState.currentQuery = query;
        const definition = tableDefinitions[appState.currentPage];
        document.getElementById("table-container").innerHTML = renderTable(definition.columns, definition.rows(), appState.currentQuery, "No records yet. Add a record to get started.");
      }
    } else if (query.length > 1) {
      setPage("students");
      const tableSearch = document.getElementById("table-search");
      if (tableSearch) {
        tableSearch.value = query;
        appState.currentQuery = query;
        document.getElementById("table-container").innerHTML = renderTable(tableDefinitions.students.columns, tableDefinitions.students.rows(), query, "No records yet.");
      }
    }
  }
  if (event.target.id === "table-search") {
    appState.currentQuery = event.target.value.trim();
    const definition = tableDefinitions[appState.currentPage];
    document.getElementById("table-container").innerHTML = renderTable(definition.columns, definition.rows(), appState.currentQuery, "No records yet. Add a record to get started.");
  }
}

document.addEventListener("click", handleClick);
document.addEventListener("input", handleSearch);
document.addEventListener("change", event => {
  if (event.target.id === "boarder-status-filter") {
    const definition = tableDefinitions.students;
    document.getElementById("table-container").innerHTML = renderTable(
      definition.columns,
      definition.rows(),
      appState.currentQuery,
      "No records yet. Add a record to get started."
    );
  } else if (["report-student", "report-examination"].includes(event.target.id)) {
    updateReportConsent();
  } else if (["report-breakdown-group", "report-breakdown-year"].includes(event.target.id)) {
    updateEnrollmentBreakdown();
  } else if (event.target.id === "report-summary-year") {
    updateYearSummary();
  }
});
document.getElementById("record-form").addEventListener("submit", event => handleFormSubmit(event, refreshData, notify));
document.getElementById("login-form").addEventListener("submit", async event => {
  event.preventDefault();
  const form = event.currentTarget;
  const submitButton = form.querySelector('button[type="submit"]');
  const errorHost = document.getElementById("login-error");
  submitButton.disabled = true;
  errorHost.textContent = "";
  try {
    const values = Object.fromEntries(new FormData(form).entries());
    const login = await apiRequest("/api/auth/login", { method: "POST", body: values });
    appState.accessToken = login.token;
    await loadApplication(login.user);
  } catch (error) {
    errorHost.textContent = error.message || "Unable to sign in.";
  } finally {
    submitButton.disabled = false;
  }
});
