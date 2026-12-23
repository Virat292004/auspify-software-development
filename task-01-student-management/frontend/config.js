export default {
  title: "Student Register", label: "student", route: "/students", mark: "SR",
  description: "Find and maintain your department’s student records.",
  search: "Search name or roll number", identity: "roll",
  fields: [
    ["roll", "Roll number"], ["name", "Full name"], ["email", "Email", "email"],
    ["department", "Department"], ["semester", "Semester", "number", 1, 8],
    ["enrolled", "Enrollment date", "date"],
  ],
  columns: [["roll", "Roll number"], ["name", "Student"], ["department", "Department"], ["semester", "Semester"]],
};
