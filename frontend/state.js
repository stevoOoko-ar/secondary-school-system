export const pageMeta = {
  overview: ["Overview", "A quick look at your school today", "Workspace"],
  students: ["Students", "Manage student records and profiles", "School"],
  guardians: ["Guardians", "Manage family contacts and student relationships", "School"],
  teachers: ["Teachers", "Manage staff records and teaching status", "School"],
  classes: ["Classes", "Manage form levels and streams", "School"],
  enrollments: ["Enrollments", "Track student placements by academic year and term", "School"],
  subjects: ["Subjects", "Manage the subjects taught at your school", "School"],
  attendance: ["Attendance", "Create class sheets and review attendance rates", "Academics"],
  examinations: ["Examinations", "Schedule exams by academic year and term", "Academics"],
  results: ["Results", "Record marks and review examination performance", "Academics"],
  fees: ["Fees", "Manage fee structures, assessments and payments", "Finance"],
  reports: ["Reports", "Export examination results and review school enrollment", "Insights"]
};

export const appState = {
  store: null,
  accessToken: null,
  currentUser: null,
  currentPage: "overview",
  currentQuery: "",
  currentYear: new Date().getFullYear(),
  lastSavedAt: null,
  toastTimer: null
};
