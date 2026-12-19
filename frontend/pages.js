import { appState, pageMeta } from "./state.js";
import * as utils from "./utils.js";

export function pageHeading(title, description, eyebrow, action = "") {
  return `<div class="page-heading"><div><div class="eyebrow">${utils.escapeHtml(eyebrow)}</div><h1>${utils.escapeHtml(title)}</h1><p class="page-description">${utils.escapeHtml(description)}</p></div>${action}</div>`;
}

export function statCard(label, value, note, icon) {
  return `<article class="stat-card"><div class="stat-top"><span>${utils.escapeHtml(label)}</span><span class="stat-icon">${icon}</span></div><strong class="stat-value">${utils.escapeHtml(value)}</strong><div class="stat-note">${note}</div></article>`;
}

export function renderDashboard() {
  const activeStudents = appState.store.students.filter(student => student.status === "Active").length;
  const activeTeachers = appState.store.teachers.filter(teacher => teacher.isActive).length;
  const currentEnrollments = appState.store.enrollments.filter(item => item.academicYear === appState.currentYear);
  const currentStudentCount = new Set(currentEnrollments.map(item => item.studentId)).size;
  const outstanding = appState.store.feeAssessments.reduce((total, assessment) => total + Math.max(0, utils.feeBalance(assessment)), 0);
  const now = new Date();
  const today = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
  const attendanceToday = appState.store.attendance.filter(item => item.attendanceDate === today);
  const presentToday = attendanceToday.filter(item => item.status === "Present" || item.status === "Late").length;
  const attendanceRate = attendanceToday.length ? Math.round((presentToday / attendanceToday.length) * 100) : 0;
  const formCounts = [1, 2, 3, 4].map(level => new Set(currentEnrollments.filter(enrollment => {
    const schoolClass = appState.store.classes.find(item => item.id === enrollment.classId);
    return schoolClass?.formLevel === level;
  }).map(enrollment => enrollment.studentId)).size);
  const maxForm = Math.max(1, ...formCounts);
  const chart = formCounts.map((count, index) => `<div class="bar-group"><span class="bar-value">${count}</span><div class="bar" style="height:${Math.max(3, (count / maxForm) * 82)}%"></div><span class="bar-label">Form ${index + 1}</span></div>`).join("");
  const statusCounts = ["Present", "Absent", "Late", "Excused"].map(status => [status, attendanceToday.filter(item => item.status === status).length]);
  const statusRows = statusCounts.map(([status, count], index) => `<div class="summary-row"><span class="summary-row-label"><span class="mini-dot ${["", "red", "yellow", "blue"][index]}"></span>${status}</span><strong class="summary-row-value">${count}</strong></div>`).join("");
  const latestPayments = [...appState.store.payments].sort((a, b) => b.id - a.id).slice(0, 4);
  const paymentRows = latestPayments.length ? latestPayments.map(payment => {
    const assessment = appState.store.feeAssessments.find(item => item.id === payment.assessmentId);
    const student = assessment ? utils.studentName(assessment.studentId) : "Student";
    return `<tr><td><div class="primary-cell"><span class="person-avatar">${utils.escapeHtml(utils.initials(...student.split(" ").slice(0, 2)))}</span><span>${utils.escapeHtml(student)}<span class="secondary-cell">${utils.escapeHtml(payment.paymentMethod)} · ${utils.escapeHtml(payment.paymentDate)}</span></span></div></td><td>${utils.escapeHtml(utils.formatCurrency(payment.amount))}</td></tr>`;
  }).join("") : `<tr><td colspan="2" class="empty-state">No payments recorded yet.</td></tr>`;
  const displayName = appState.currentUser?.display_name || "there";
  const todayLabel = new Intl.DateTimeFormat("en-KE", { weekday: "long", year: "numeric", month: "long", day: "numeric" }).format(new Date());
  return `${pageHeading(`Good morning, ${displayName}`, "Here’s what’s happening across your school today.", todayLabel)}
    <div class="stat-grid">
      ${statCard("Active students", activeStudents, `of ${appState.store.students.length} student records`, "♙")}
      ${statCard("Active teachers", activeTeachers, `of ${appState.store.teachers.length} staff records`, "♧")}
      ${statCard("Current enrollments", currentStudentCount, `students enrolled in ${appState.currentYear}`, "⇄")}
      ${statCard("Outstanding fees", utils.formatCurrency(outstanding), "across assessed student accounts", "◉")}
    </div>
    <div class="dashboard-grid">
      <section class="panel"><div class="panel-header"><div><h2>Student enrollment</h2><p>Current year enrollment by form level</p></div><button class="text-button" type="button" data-page="reports">View reports →</button></div><div class="chart-area"><div class="bar-chart">${chart}</div><div class="chart-legend"><span class="legend-dot"></span> Students enrolled in ${appState.currentYear}</div></div></section>
      <section class="panel"><div class="panel-header"><div><h2>Today’s attendance</h2><p>${attendanceRate}% present or late · ${attendanceToday.length} records</p></div><button class="text-button" type="button" data-page="attendance">View all →</button></div><div class="summary-list">${statusRows}</div></section>
    </div>
    <div class="two-panels">
      <section class="panel"><div class="panel-header"><div><h2>Recent fee payments</h2><p>Latest transactions recorded</p></div><button class="text-button" type="button" data-page="fees">View fees →</button></div><div class="table-wrap" style="border:0;border-radius:0"><table><thead><tr><th>Student</th><th>Amount</th></tr></thead><tbody>${paymentRows}</tbody></table></div></section>
      <section class="panel"><div class="panel-header"><div><h2>School at a glance</h2><p>Records currently in the workspace</p></div></div><div class="summary-list">${[
        ["Classes", appState.store.classes.length, ""], ["Subjects", appState.store.subjects.length, "yellow"], ["Examinations", appState.store.examinations.length, "blue"], ["Guardians", appState.store.guardians.length, "red"]
      ].map(([label, count, color]) => `<div class="summary-row"><span class="summary-row-label"><span class="mini-dot ${color}"></span>${label}</span><strong class="summary-row-value">${count}</strong></div>`).join("")}</div></section>
    </div>`;
}

export const tableDefinitions = {
  students: {
    add: ["student", "Add student"],
    searchPlaceholder: "Search name or admission number...",
    columns: ["Student", "Admission number", "Current class", "Gender", "Boarder status", "Status", "Actions"],
    rows: () => appState.store.students.map(student => {
      const enrollment = utils.currentEnrollment(student.id);
      return { search: `${student.firstName} ${student.lastName} ${student.admissionNumber} ${student.status} ${student.nationalId || ""} ${student.kemisNumber || ""} ${student.boarderStatus || ""} ${student.homeCounty || ""} ${student.homeSubcounty || ""}`, boarderStatus: student.boarderStatus || "Day", cells: [
        utils.personCell(student.firstName, student.lastName, student.admissionNumber),
        utils.escapeHtml(student.admissionNumber),
        utils.escapeHtml(enrollment ? utils.className(enrollment.classId) : "—"),
        utils.escapeHtml(utils.capitalize(student.gender)),
        utils.escapeHtml(student.boarderStatus || "Day"),
        utils.statusBadge(student.status),
        `<button class="row-action" type="button" data-action="student-contacts" data-id="${student.id}">Contacts</button><button class="row-action" type="button" data-action="student-edit" data-id="${student.id}">Edit</button><button class="row-action" type="button" data-action="student-profile" data-id="${student.id}">Profile</button><button class="row-action" type="button" data-action="student-status" data-id="${student.id}">Status</button>`
      ] };
    })
  },
  guardians: {
    add: ["guardian", "Add guardian"],
    extra: ["guardian-link", "Link to student"],
    searchPlaceholder: "Search guardian or phone...",
    columns: ["Guardian", "Phone number", "Email", "Linked students", "Actions"],
    rows: () => appState.store.guardians.map(guardian => {
      const links = appState.store.guardianLinks.filter(link => link.guardianId === guardian.id);
      return { search: `${guardian.firstName} ${guardian.lastName} ${guardian.phoneNumber} ${guardian.email || ""}`, cells: [
        utils.personCell(guardian.firstName, guardian.lastName, `Guardian #${guardian.id}`),
        utils.escapeHtml(guardian.phoneNumber),
        utils.escapeHtml(guardian.email || "—"),
        utils.escapeHtml(links.map(link => utils.studentName(link.studentId)).join(", ") || "—"),
        `<span class="muted-label">${links.length} linked</span>`
      ] };
    })
  },
  teachers: {
    add: ["teacher", "Add teacher"],
    extras: [["teacher-qualification", "Add qualification"]],
    searchPlaceholder: "Search teacher, employee or TSC number...",
    columns: ["Teacher", "Employee number", "TSC number", "Qualification", "Other qualifications", "Email", "Phone", "Employment date", "Status", "Actions"],
    rows: () => appState.store.teachers.map(teacher => ({ search: `${teacher.firstName} ${teacher.lastName} ${teacher.employeeNumber} ${teacher.tsNumber} ${teacher.qualification} ${teacher.email}`, cells: [
      utils.personCell(teacher.firstName, teacher.lastName, teacher.employeeNumber),
      utils.escapeHtml(teacher.employeeNumber),
      utils.escapeHtml(teacher.tsNumber || "—"),
      utils.escapeHtml(teacher.qualification || "—"),
      utils.escapeHtml(appState.store.teacherQualifications.filter(item => item.teacherId === teacher.id).map(item => item.qualification).join(", ") || "—"),
      utils.escapeHtml(teacher.email || "—"), utils.escapeHtml(teacher.phoneNumber || "—"),
      utils.escapeHtml(teacher.employmentDate), utils.statusBadge(teacher.isActive ? "Active" : "Inactive"),
      `<button class="row-action" type="button" data-action="teacher-toggle" data-id="${teacher.id}">${teacher.isActive ? "Deactivate" : "Activate"}</button>`
    ] }))
  },
  classes: {
    add: ["schoolClass", "Add class"],
    extras: [["class-teacher", "Assign class teacher"]],
    searchPlaceholder: "Search form or stream...",
    columns: ["Class", "Form level", "Stream", "Class teacher", "Students enrolled"],
    rows: () => appState.store.classes.map(schoolClass => {
      const enrollments = appState.store.enrollments.filter(item => item.classId === schoolClass.id && item.academicYear === appState.currentYear);
      const classTeacher = appState.store.classTeachers.find(item => item.classId === schoolClass.id && item.academicYear === appState.currentYear);
      return { search: `form ${schoolClass.formLevel} ${schoolClass.streamName}`, cells: [
        `<strong>Form ${schoolClass.formLevel} ${utils.escapeHtml(schoolClass.streamName)}</strong>`,
        `Form ${schoolClass.formLevel}`, utils.escapeHtml(schoolClass.streamName),
        utils.escapeHtml(classTeacher?.isFormTeacher ? `${classTeacher.teacherFirstName} ${classTeacher.teacherLastName}` : "—"),
        new Set(enrollments.map(item => item.studentId)).size
      ] };
    })
  },
  enrollments: {
    add: ["enrollment", "Enroll student"],
    searchPlaceholder: "Search student, class or year...",
    columns: ["Student", "Class", "Academic year", "Term", "Enrollment date", "Actions"],
    rows: () => appState.store.enrollments.map(enrollment => {
      const student = appState.store.students.find(item => item.id === enrollment.studentId);
      return { search: `${student?.firstName || ""} ${student?.lastName || ""} ${student?.admissionNumber || ""} ${utils.className(enrollment.classId)} ${enrollment.academicYear}`, cells: [
        utils.personCell(student?.firstName || "Unknown", student?.lastName || "student", student?.admissionNumber || ""),
        utils.escapeHtml(utils.className(enrollment.classId)), enrollment.academicYear, `Term ${enrollment.term}`, utils.escapeHtml(enrollment.enrollmentDate),
        enrollment.academicYear >= appState.currentYear ? `<button class="row-action" type="button" data-action="transfer" data-id="${enrollment.id}">Transfer</button>` : "—"
      ] };
    })
  },
  subjects: {
    add: ["subject", "Add subject"],
    extras: [["teacher-subject", "Assign teacher"], ["class-subject", "Assign to class"]],
    searchPlaceholder: "Search subject code or name...",
    columns: ["Subject", "Subject code", "Assigned teachers", "Class assignments"],
    rows: () => appState.store.subjects.map(subject => {
      const teachers = appState.store.teacherSubjects.filter(item => item.subjectId === subject.id).map(item => {
        const name = utils.teacherName(item.teacherId);
        return `${utils.escapeHtml(name)} <button class="row-action" type="button" data-action="unassign-subject" data-teacher-id="${item.teacherId}" data-subject-id="${subject.id}" aria-label="Remove ${utils.escapeHtml(name)} from subject">×</button>`;
      });
      const classAssignments = appState.store.classSubjects.filter(item => item.subjectId === subject.id).map(item =>
        `Form ${item.formLevel} ${utils.escapeHtml(item.streamName)} · ${utils.escapeHtml(item.teacherFirstName)} ${utils.escapeHtml(item.teacherLastName)} · ${item.academicYear} T${item.term} · ${item.weeklyPeriods} periods/week`
      );
      return { search: `${subject.subjectCode} ${subject.subjectName}`, cells: [
        `<strong>${utils.escapeHtml(subject.subjectName)}</strong>`, utils.escapeHtml(subject.subjectCode),
        teachers.join(" ") || "Not assigned", classAssignments.join("<br>") || "Not assigned to a class"
      ] };
    })
  },
  attendance: {
    add: ["attendance", "Record attendance"],
    extras: [
      ["attendance-sheet", "Create class sheet"],
      ["attendance-report", "Monthly report"],
      ["term-attendance-report", "Term report"],
      ["conduct-grade", "Conduct grade"]
    ],
    searchPlaceholder: "Search student or attendance status...",
    columns: ["Student", "Admission number", "Date", "Class", "Period", "Status", "Absence reason"],
    rows: () => [...appState.store.attendance].sort((a, b) => b.attendanceDate.localeCompare(a.attendanceDate)).map(record => {
      const student = appState.store.students.find(item => item.id === record.studentId);
      const enrollment = utils.currentEnrollment(record.studentId);
      return { search: `${student?.firstName || ""} ${student?.lastName || ""} ${student?.admissionNumber || ""} ${record.status} ${record.attendanceDate} ${record.absenceReason || ""}`, cells: [
        utils.personCell(student?.firstName || "Unknown", student?.lastName || "student", ""),
        utils.escapeHtml(student?.admissionNumber || "—"), utils.escapeHtml(record.attendanceDate),
        utils.escapeHtml(record.classId ? utils.className(record.classId) : (enrollment ? utils.className(enrollment.classId) : "—")),
        record.periodNumber ? record.periodNumber : "Daily", utils.statusBadge(record.status),
        utils.escapeHtml(record.absenceReason || "—")
      ] };
    })
  },
  examinations: {
    add: ["examination", "Create examination"],
    searchPlaceholder: "Search examination or year...",
    columns: ["Examination", "Type", "Academic year", "Term", "Start date", "End date", "Results"],
    rows: () => appState.store.examinations.map(exam => ({ search: `${exam.examName} ${exam.examType} ${exam.academicYear} term ${exam.term}`, cells: [
      `<strong>${utils.escapeHtml(exam.examName)}</strong>`, utils.escapeHtml(exam.examType),
      exam.academicYear, `Term ${exam.term}`,
      utils.escapeHtml(exam.startDate), utils.escapeHtml(exam.endDate),
      appState.store.results.filter(result => result.examinationId === exam.id).length
    ] }))
  },
  results: {
    add: ["result", "Record marks"],
    searchPlaceholder: "Search student, subject or exam...",
    extras: [["update-result", "Update marks"], ["grading-scale", "Add grading rule"]],
    columns: ["Student", "Examination", "Subject", "CA / tests / exam", "Total", "Grade", "Aggregate", "Division", "Class position", "Form position", "Remark"],
    rows: () => appState.store.results.map(result => {
      const student = appState.store.students.find(item => item.id === result.studentId);
      const components = appState.store.resultComponents.filter(item => item.resultId === result.id);
      const componentSummary = components.map(item =>
        `${utils.escapeHtml(item.componentType)} ${utils.escapeHtml(item.label)}: ${Number(item.score)}/${Number(item.maximumScore)}`
      ).join("<br>") || "Overall mark only";
      return { search: `${student?.firstName || ""} ${student?.lastName || ""} ${utils.subjectName(result.subjectId)} ${utils.examinationName(result.examinationId)}`, cells: [
        utils.personCell(student?.firstName || "Unknown", student?.lastName || "student", student?.admissionNumber || ""),
        utils.escapeHtml(utils.examinationName(result.examinationId)), utils.escapeHtml(utils.subjectName(result.subjectId)),
        componentSummary, `${Number(result.marks).toFixed(2)}%`,
        `<span class="status">${utils.escapeHtml(result.grade || "—")}</span>`,
        result.aggregate === null || result.aggregate === undefined ? "—" : Number(result.aggregate).toFixed(2),
        utils.escapeHtml(result.division === "NULL" ? "Pending" : result.division || "—"),
        result.classPosition || "—", result.formPosition || "—",
        utils.escapeHtml(result.remark || "—")
      ] };
    })
  }
};

export function renderTable(columns, rows, query, emptyMessage) {
  const hasBoarderStatus = rows.some(row =>
    Object.prototype.hasOwnProperty.call(row, "boarderStatus")
  );
  const boarderStatus = hasBoarderStatus
    ? document.getElementById("boarder-status-filter")?.value || ""
    : "";
  const filtered = rows.filter(row =>
    row.search.toLowerCase().includes(query.toLowerCase()) &&
    (!boarderStatus || row.boarderStatus === boarderStatus)
  );
  const header = `<thead><tr>${columns.map(column => `<th>${utils.escapeHtml(column)}</th>`).join("")}</tr></thead>`;
  const body = filtered.length
    ? `<tbody>${filtered.map(row => `<tr>${row.cells.map(cell => `<td>${cell}</td>`).join("")}</tr>`).join("")}</tbody>`
    : `<tbody><tr><td colspan="${columns.length}" class="empty-state">${utils.escapeHtml(query ? "No records match your search." : emptyMessage)}</td></tr></tbody>`;
  return `<div class="table-wrap"><table>${header}${body}</table><div class="table-footer"><span>Showing ${filtered.length} of ${rows.length} records</span><span>Academic year ${appState.currentYear}</span></div></div>`;
}

export function renderRecordPage(page) {
  if (page === "fees") return renderFeesPage();
  const definition = tableDefinitions[page];
  const [title, description, eyebrow] = pageMeta[page];
  const rows = definition.rows();
  const addButton = `<button class="button button-primary" type="button" data-open-form="${definition.add[0]}"><span class="button-plus">+</span>${utils.escapeHtml(definition.add[1])}</button>`;
  const extras = definition.extras || (definition.extra ? [definition.extra] : []);
  const extraButtons = extras.map(([name, label]) =>
    `<button class="button button-quiet" type="button" data-open-form="${name}">${utils.escapeHtml(label)}</button>`
  ).join("");
  const boarderFilter = page === "students" ? `<label class="toolbar-search"><span>Boarding</span><select id="boarder-status-filter"><option value="">All statuses</option><option value="Boarder">Boarder</option><option value="Day">Day</option><option value="Commuter">Commuter</option></select></label>` : "";
  const toolbar = `<div class="toolbar"><label class="toolbar-search"><span>⌕</span><input id="table-search" type="search" placeholder="${utils.escapeHtml(definition.searchPlaceholder)}" value="${utils.escapeHtml(appState.currentQuery)}"></label>${boarderFilter}<span class="spacer"></span><span class="muted-label">${rows.length} total</span>${extraButtons}${addButton}</div>`;
  const gradingRules = page === "results" ? `
    <div class="subsection"><div class="subsection-heading"><h2>Grading scales</h2><span class="muted-label">${appState.store.gradingScales.length} score ranges</span></div>
      <div class="table-wrap"><table><thead><tr><th>Scale</th><th>Score range</th><th>Grade</th><th>Remark</th><th>Actions</th></tr></thead><tbody>
      ${appState.store.gradingScales.map(rule => `<tr><td>${utils.escapeHtml(rule.scaleName)}</td><td>${Number(rule.minimumScore).toFixed(2)}–${Number(rule.maximumScore).toFixed(2)}</td><td>${utils.escapeHtml(rule.grade)}</td><td>${utils.escapeHtml(rule.remark)}</td><td><button class="row-action" type="button" data-action="edit-grading-scale" data-id="${rule.id}">Edit</button><button class="row-action" type="button" data-action="delete-grading-scale" data-id="${rule.id}">Remove</button></td></tr>`).join("") || `<tr><td colspan="5" class="empty-state">No grading rules configured.</td></tr>`}
      </tbody></table></div></div>` : "";
  const kcseCandidates = page === "examinations" ? `
    <div class="subsection"><div class="subsection-heading"><h2>KCSE Candidate List</h2><span class="muted-label">${appState.store.kcseCandidates.length} candidates entered</span></div>
      <div class="table-wrap"><table><thead><tr><th>Student</th><th>Admission number</th><th>KCSE examination</th><th>Academic year</th><th>8-point aggregate</th><th>Predicted division</th><th>Class position</th><th>Form position</th></tr></thead><tbody>
      ${appState.store.kcseCandidates.map(candidate => `<tr><td>${utils.personCell(candidate.firstName, candidate.lastName, "")}</td><td>${utils.escapeHtml(candidate.admissionNumber)}</td><td>${utils.escapeHtml(candidate.examName)}</td><td>${candidate.academicYear}</td><td>${candidate.aggregate == null ? "—" : Number(candidate.aggregate).toFixed(2)}</td><td>${!candidate.predictedDivision || candidate.predictedDivision === "NULL" ? `Pending (${candidate.resultCount}/7 subjects)` : utils.escapeHtml(candidate.predictedDivision)}</td><td>${candidate.classPosition || "—"}</td><td>${candidate.formPosition || "—"}</td></tr>`).join("") || `<tr><td colspan="8" class="empty-state">No Form 4 KCSE candidates are enrolled for these examinations.</td></tr>`}
      </tbody></table></div></div>` : "";
  const conductGrades = page === "attendance" ? `
    <div class="subsection"><div class="subsection-heading"><h2>Term conduct grades</h2><span class="muted-label">${appState.store.conductGrades.length} records</span></div>
      <div class="table-wrap"><table><thead><tr><th>Student</th><th>Academic year</th><th>Term</th><th>Grade</th><th>Remarks</th></tr></thead><tbody>
      ${appState.store.conductGrades.map(item => `<tr><td>${utils.escapeHtml(utils.studentName(item.studentId))}</td><td>${item.academicYear}</td><td>Term ${item.term}</td><td>${utils.escapeHtml(item.grade)}</td><td>${utils.escapeHtml(item.remarks || "—")}</td></tr>`).join("") || `<tr><td colspan="5" class="empty-state">No conduct grades recorded.</td></tr>`}
      </tbody></table></div></div>` : "";
  return `${pageHeading(title, description, eyebrow)}${toolbar}<div id="table-container">${renderTable(definition.columns, rows, appState.currentQuery, "No records yet. Add a record to get started.")}</div>${kcseCandidates}${conductGrades}${gradingRules}`;
}

export function renderFeesPage() {
  const [title, description, eyebrow] = pageMeta.fees;
  const assessed = appState.store.feeAssessments.reduce((sum, item) => sum + Number(item.amountDue), 0);
  const paid = appState.store.payments.reduce((sum, item) => sum + Number(item.amount), 0);
  const outstanding = appState.store.feeAssessments.reduce((sum, item) => sum + Math.max(0, utils.feeBalance(item)), 0);
  const accountsWithBalance = appState.store.feeAssessments.filter(item => utils.feeBalance(item) > 0).length;
  const structures = appState.store.feeStructures.map(item => `<tr><td><strong>${utils.escapeHtml(item.name)}</strong></td><td>${item.academicYear}</td><td>Term ${item.term}</td><td>${utils.escapeHtml(utils.formatCurrency(item.boarderFee))}</td><td>${utils.escapeHtml(utils.formatCurrency(item.dayFee))}</td><td>${appState.store.feeAssessments.filter(a => a.feeStructureId === item.id).length}</td></tr>`).join("");
  const assessments = appState.store.feeAssessments.map(item => {
    const structure = appState.store.feeStructures.find(entry => entry.id === item.feeStructureId);
    const balance = utils.feeBalance(item);
    const bursaryAmount = Number(item.bursaryAmount || 0);
    const netAmountDue = Number(item.amountDue) - bursaryAmount;
    const badge = balance <= 0 ? utils.statusBadge("Paid") : balance < netAmountDue ? utils.statusBadge("Partial") : utils.statusBadge("Pending");
    const paidAmount = Number(item.amountDue) - bursaryAmount - balance;
    return `<tr><td>${utils.personCell(...utils.studentName(item.studentId).split(" ").slice(0, 2), `#${item.studentId}`)}</td><td>${utils.escapeHtml(structure?.name || "Fee")}</td><td>${structure ? `${structure.academicYear} T${structure.term}` : "—"}</td><td>${utils.escapeHtml(utils.formatCurrency(item.amountDue))}</td><td>${utils.escapeHtml(utils.formatCurrency(bursaryAmount))}</td><td>${utils.escapeHtml(utils.formatCurrency(Math.max(0, paidAmount)))}</td><td>${utils.escapeHtml(utils.formatCurrency(Math.max(0, balance)))}</td><td>${badge}</td><td><button class="row-action" type="button" data-action="pay-assessment" data-id="${item.id}">Record payment</button></td></tr>`;
  }).join("");
  const payments = [...appState.store.payments].sort((a, b) => b.id - a.id).map(item => {
    const assessment = appState.store.feeAssessments.find(entry => entry.id === item.assessmentId);
    const student = assessment ? utils.studentName(assessment.studentId) : "Unknown student";
    return `<tr><td>${utils.escapeHtml(student)}</td><td>${utils.escapeHtml(utils.formatCurrency(item.amount))}</td><td>${utils.escapeHtml(item.paymentMethod)}</td><td>${utils.escapeHtml(item.reference || "—")}</td><td>${utils.escapeHtml(item.mpesaReceiptNumber || "—")}</td><td>${utils.escapeHtml(item.paymentDate)}</td></tr>`;
  }).join("");
  const balancesByTerm = new Map();
  appState.store.feeAssessments.forEach(item => {
    const structure = appState.store.feeStructures.find(entry => entry.id === item.feeStructureId);
    if (!structure) return;
    const key = `${item.studentId}:${structure.academicYear}:${structure.term}`;
    const report = balancesByTerm.get(key) || {
      studentId: item.studentId,
      academicYear: structure.academicYear,
      term: structure.term,
      amountDue: 0,
      bursaryAmount: 0,
      paid: 0,
      balance: 0
    };
    const bursaryAmount = Number(item.bursaryAmount || 0);
    const balance = utils.feeBalance(item);
    report.amountDue += Number(item.amountDue);
    report.bursaryAmount += bursaryAmount;
    report.paid += Number(item.amountDue) - bursaryAmount - balance;
    report.balance += balance;
    balancesByTerm.set(key, report);
  });
  const balanceRows = [...balancesByTerm.values()]
    .sort((a, b) => b.academicYear - a.academicYear || a.term - b.term || a.studentId - b.studentId)
    .map(item => `<tr><td>${utils.escapeHtml(utils.studentName(item.studentId))}</td><td>${item.academicYear}</td><td>Term ${item.term}</td><td>${utils.escapeHtml(utils.formatCurrency(item.amountDue))}</td><td>${utils.escapeHtml(utils.formatCurrency(item.bursaryAmount))}</td><td>${utils.escapeHtml(utils.formatCurrency(item.paid))}</td><td>${utils.escapeHtml(utils.formatCurrency(Math.max(0, item.balance)))}</td></tr>`)
    .join("");
  return `${pageHeading(title, description, eyebrow, `<button class="button button-primary" type="button" data-open-form="fee-structure"><span class="button-plus">+</span>Create fee structure</button>`)}
    <div class="stat-grid">
      ${statCard("Total assessed", utils.formatCurrency(assessed), `${appState.store.feeAssessments.length} student assessments`, "◉")}
      ${statCard("Payments received", utils.formatCurrency(paid), `${appState.store.payments.length} recorded transactions`, "✓")}
      ${statCard("Outstanding balance", utils.formatCurrency(outstanding), `${accountsWithBalance} accounts with a balance`, "◷")}
      ${statCard("Fee structures", appState.store.feeStructures.length, "Term-specific boarder and day rates", "▤")}
    </div>
    <section class="panel data-section"><div class="panel-header"><div><h2>Fee assessments</h2><p>Charges, bursaries, payments and remaining balances by student.</p></div><button class="button button-quiet button-small" type="button" data-open-form="fee-assessment">Assess a fee</button></div>
      <div class="table-wrap"><table><thead><tr><th>Student</th><th>Fee</th><th>Year / term</th><th>Gross due</th><th>Bursary</th><th>Paid</th><th>Balance</th><th>Status</th><th>Actions</th></tr></thead><tbody>${assessments || `<tr><td colspan="9" class="empty-state">No fee assessments recorded.</td></tr>`}</tbody></table></div></section>
    <section class="panel data-section"><div class="panel-header"><div><h2>Fee structures</h2><p>Term-specific rates for boarder and day students.</p></div><span class="muted-label">${appState.store.feeStructures.length} structures</span></div>
      <div class="table-wrap"><table><thead><tr><th>Fee name</th><th>Academic year</th><th>Term</th><th>Boarder fee</th><th>Day fee</th><th>Assessments</th></tr></thead><tbody>${structures || `<tr><td colspan="6" class="empty-state">No fee structures created.</td></tr>`}</tbody></table></div></section>
    <section class="panel data-section"><div class="panel-header"><div><h2>Fee balance by student and term</h2><p>Totals show gross charges, bursaries applied, payments received and net balance.</p></div></div>
      <div class="table-wrap"><table><thead><tr><th>Student</th><th>Academic year</th><th>Term</th><th>Gross due</th><th>Bursary</th><th>Paid</th><th>Balance</th></tr></thead><tbody>${balanceRows || `<tr><td colspan="7" class="empty-state">No fee balances to report.</td></tr>`}</tbody></table></div></section>
    <section class="panel data-section"><div class="panel-header"><div><h2>Payment history</h2><p>Recorded payments with references and M-Pesa receipts.</p></div><span class="muted-label">${appState.store.payments.length} transactions</span></div>
      <div class="table-wrap"><table><thead><tr><th>Student</th><th>Amount</th><th>Method</th><th>Reference</th><th>M-Pesa receipt</th><th>Date</th></tr></thead><tbody>${payments || `<tr><td colspan="6" class="empty-state">No payments recorded.</td></tr>`}</tbody></table></div></section>`;
}

function enrollmentYears() {
  return [...new Set(appState.store.enrollments.map(item => Number(item.academicYear)))]
    .filter(Number.isInteger)
    .sort((left, right) => right - left);
}

function yearOptions(years, selectedYear) {
  if (!years.length) return `<option value="">No enrollment years</option>`;
  return years.map(year =>
    `<option value="${year}"${year === selectedYear ? " selected" : ""}>${year}</option>`
  ).join("");
}

export function renderEnrollmentBreakdown(groupBy, academicYear, filter = "") {
  let rows;
  if (groupBy === "class") {
    const year = Number(academicYear);
    if (!academicYear || !Number.isInteger(year)) {
      return `<div class="empty-state">No enrollment records are available yet.</div>`;
    }
    rows = appState.store.classes.map(schoolClass => ({
      label: `Form ${schoolClass.formLevel} ${schoolClass.streamName}`,
      count: new Set(appState.store.enrollments
        .filter(item => item.classId === schoolClass.id && item.academicYear === year)
        .map(item => item.studentId)).size
    }));
  } else {
    const statuses = [...new Set([
      "Active", "Transfered", "Graduated", "Withdrawn",
      ...appState.store.students.map(student => student.status).filter(Boolean)
    ])];
    rows = statuses.map(status => ({
      label: status,
      count: appState.store.students.filter(student => student.status === status).length
    }));
  }

  const query = filter.trim().toLowerCase();
  rows = rows.filter(item => item.label.toLowerCase().includes(query));
  if (!rows.length) {
    return `<div class="empty-state">${query ? "No categories match this filter." : "No data is available for this view."}</div>`;
  }
  const maximum = Math.max(1, ...rows.map(item => item.count));
  return rows.map(item => {
    const width = Math.round((item.count / maximum) * 100);
    return `<div class="report-bar-row"><span>${utils.escapeHtml(item.label)}</span><div class="report-track"><div class="report-fill" style="width:${width}%"></div></div><strong>${item.count}</strong></div>`;
  }).join("");
}

export function renderYearSummary(academicYear) {
  const year = Number(academicYear);
  if (!academicYear || !Number.isInteger(year)) {
    return `<div class="empty-state">No enrollment records are available yet.</div>`;
  }

  const entries = appState.store.enrollments;
  const current = entries.filter(item => item.academicYear === year);
  if (!current.length) {
    return `<div class="empty-state">No enrollment records for ${year}.</div>`;
  }
  const previous = entries.filter(item => item.academicYear === year - 1);
  const currentStudents = new Set(current.map(item => item.studentId)).size;
  const previousStudents = new Set(previous.map(item => item.studentId)).size;
  const currentClasses = new Set(current.map(item => item.classId)).size;
  const previousClasses = new Set(previous.map(item => item.classId)).size;
  const studentChange = !previous.length
    ? "No prior-year baseline"
    : previousStudents === 0
      ? "New enrollment year"
      : `${currentStudents >= previousStudents ? "+" : ""}${((currentStudents - previousStudents) / previousStudents * 100).toFixed(1)}% vs ${year - 1}`;
  const classChange = !previous.length
    ? "No prior-year baseline"
    : `${currentClasses - previousClasses > 0 ? "+" : ""}${currentClasses - previousClasses} vs ${year - 1}`;
  const studentChangeClass = !previous.length
    ? "neutral"
    : currentStudents >= previousStudents ? "positive" : "negative";
  const classChangeClass = !previous.length
    ? "neutral"
    : currentClasses >= previousClasses ? "positive" : "negative";

  return `<div class="year-summary-grid">
      <article class="year-summary-metric"><span>Students enrolled</span><strong>${currentStudents}</strong><small class="${studentChangeClass}">${utils.escapeHtml(studentChange)}</small></article>
      <article class="year-summary-metric"><span>Classes used</span><strong>${currentClasses}</strong><small class="${classChangeClass}">${utils.escapeHtml(classChange)}</small></article>
    </div>`;
}

export function renderReports() {
  const [title, description, eyebrow] = pageMeta.reports;
  const years = enrollmentYears();
  const selectedYear = years.includes(appState.currentYear) ? appState.currentYear : (years[0] || "");
  const reportStudentOptions = appState.store.students.map(student =>
    `<option value="${student.id}">${utils.escapeHtml(student.firstName)} ${utils.escapeHtml(student.lastName)} · ${utils.escapeHtml(student.admissionNumber)}</option>`
  ).join("");
  const reportExaminationOptions = appState.store.examinations.map(exam =>
    `<option value="${exam.id}">${exam.academicYear} · Term ${exam.term} · ${utils.escapeHtml(exam.examName)}</option>`
  ).join("");
  const currentStudentYearOptions = yearOptions(years, selectedYear);

  return `${pageHeading(title, description, eyebrow)}
    <section class="panel report-export-panel">
      <div class="panel-header"><div><h2>Export examination results</h2><p>Select a student and examination to export or send their results.</p></div></div>
      <div class="report-primary-content">
        <div class="report-picker">
          <label><span>Student</span><select id="report-student"><option value="">Select a student</option>${reportStudentOptions}</select></label>
          <label><span>Examination</span><select id="report-examination"><option value="">Select an examination</option>${reportExaminationOptions}</select></label>
        </div>
        <div class="report-result-actions">
          <button class="button button-primary" type="button" data-action="export-student-report">Export results CSV</button>
          <button class="button button-quiet" type="button" data-action="print-student-report">Print / Save PDF</button>
          <div class="report-send-actions">
            <span class="consent-status" id="report-consent-status" role="status" aria-live="polite">Select a student to check guardian consent.</span>
            <button class="button button-quiet" type="button" data-action="send-student-results" disabled>Send results</button>
          </div>
        </div>
      </div>
    </section>

    <section class="report-downloads">
      <div class="section-heading"><div><h2>Other exports</h2><p>Download student records and official school reporting files.</p></div></div>
      <div class="report-action-grid">
        <article class="report-action-card"><div><h3>Student records</h3><p>Download student identity and demographic data as a CSV.</p></div><button class="button button-quiet" type="button" data-action="export-students">Export student CSV</button></article>
        <article class="report-action-card"><div><h3>EMIS Form A</h3><p>Export school staffing, enrollment and boarding totals.</p></div><button class="button button-quiet" type="button" data-action="export-emis">Export Form A</button></article>
        <article class="report-action-card"><div><h3>KCSE entry list</h3><p>Download the Form 4 candidate list for the current academic year.</p></div><button class="button button-quiet" type="button" data-action="export-kcse-entry">Export candidate list</button></article>
      </div>
    </section>

    <section class="panel report-breakdown-panel">
      <div class="panel-header"><div><h2>Enrollment breakdown</h2><p id="report-breakdown-description">Student counts grouped by status across all records.</p></div></div>
      <div class="report-breakdown-controls">
        <label><span>Group by</span><select id="report-breakdown-group"><option value="status">Student status</option><option value="class">Class enrollment</option></select></label>
        <label><span>Academic year (class view)</span><select id="report-breakdown-year">${currentStudentYearOptions}</select></label>
        <label><span>Filter categories</span><input id="report-breakdown-filter" type="search" placeholder="Search status or class"></label>
      </div>
      <div class="report-panel-content" id="report-breakdown-body">${renderEnrollmentBreakdown("status", selectedYear)}</div>
    </section>

    <section class="panel report-year-panel">
      <div class="panel-header"><div><h2>Year summary</h2><p>Enrollment compared with the same academic year one year earlier.</p></div>
        <label class="year-select"><span>Academic year</span><select id="report-summary-year">${currentStudentYearOptions}</select></label>
      </div>
      <div id="report-year-summary">${renderYearSummary(selectedYear)}</div>
    </section>`;
}

export function renderPage() {
  const host = document.getElementById("page-content");
  if (appState.currentPage === "overview") host.innerHTML = renderDashboard();
  else if (appState.currentPage === "reports") host.innerHTML = renderReports();
  else host.innerHTML = renderRecordPage(appState.currentPage);
  document.getElementById("student-count").textContent = appState.store.students.length;
}

