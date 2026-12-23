export default {
  title: "Staff Directory", label: "employee", route: "/employees", mark: "SD",
  description: "Manage employee records, department assignments, and headcounts.",
  search: "Search name, code, or email", identity: "code",
  fields: [
    ["code", "Employee code"], ["name", "Full name"], ["email", "Work email", "email"],
    ["department_id", "Department", "department"], ["designation", "Designation"],
    ["joined", "Joining date", "date"], ["active", "Status", "active"],
  ],
  columns: [["code", "Employee code"], ["name", "Employee"], ["department_id", "Department"], ["designation", "Designation"], ["active", "Status"]],
};
