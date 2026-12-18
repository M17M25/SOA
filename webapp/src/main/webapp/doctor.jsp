<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.*, medibook.Html, medibook.Config, medibook.Doctor, medibook.DoctorDashboardServlet.AppointmentView" %>
<%
    String ctx = request.getContextPath();
    List<Doctor> doctors = (List<Doctor>) request.getAttribute("doctors");
    List<AppointmentView> appointments = (List<AppointmentView>) request.getAttribute("appointments");
    String selectedDoctorId = (String) request.getAttribute("selectedDoctorId");
    String selectedDate = (String) request.getAttribute("selectedDate");
    if (doctors == null || appointments == null) {
        response.sendRedirect(ctx + "/doctor");
        return;
    }
    String msg = request.getParameter("msg");
%>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Doctor Dashboard - <%= Html.esc(Config.CLINIC_NAME) %></title>
  <link rel="stylesheet" href="<%= ctx %>/css/style.css">
</head>
<body>
<div class="wrap xwide"><div class="card">
  <div class="topbar">
    <h1>Doctor Dashboard</h1>
    <span><a href="<%= ctx %>/doctors">Doctors</a> &middot; <a href="<%= ctx %>/my-appointments">My appointments</a> &middot; <a href="<%= ctx %>/logout">Log out</a></span>
  </div>

  <% if ("completed".equals(msg)) { %>
    <div class="alert ok">Appointment <%= Html.esc(request.getParameter("id") == null ? "" : request.getParameter("id")) %> was marked completed.</div>
  <% } %>

  <form class="filter" method="get" action="<%= ctx %>/doctor">
    <label for="doctor_id">Doctor:</label>
    <select name="doctor_id" id="doctor_id" required>
      <option value="">Select a doctor</option>
      <% for (Doctor doctor : doctors) { %>
        <option value="<%= doctor.getDoctorId() %>"<%= String.valueOf(doctor.getDoctorId()).equals(selectedDoctorId) ? " selected" : "" %>>
          <%= Html.esc(doctor.getName()) %>
        </option>
      <% } %>
    </select>
    <label for="date">Date:</label>
    <input type="date" name="date" id="date" value="<%= Html.esc(selectedDate) %>" required>
    <button type="submit" class="btn-sm">Load Appointments</button>
  </form>

  <% if (appointments.isEmpty()) { %>
    <p class="empty-note">No appointments found for the selected doctor and date.</p>
  <% } else { %>
  <div class="scroll">
    <table class="list">
      <thead>
        <tr><th>Appointment ID</th><th>Time</th><th>Patient Name</th><th>Reason</th><th>Status</th><th></th></tr>
      </thead>
      <tbody>
      <% for (AppointmentView item : appointments) {
           int appointmentId = item.getAppointmentId();
           String patientName = item.getPatientName();
           String time = item.getTime();
           String reason = item.getReason();
           String status = item.getStatus();
      %>
        <tr>
          <td><%= appointmentId %></td>
          <td><%= Html.esc(time == null ? "-" : time) %></td>
          <td><%= Html.esc(patientName == null ? "-" : patientName) %></td>
          <td><%= Html.esc(reason == null || reason.isBlank() ? "-" : reason) %></td>
          <td><span class="badge <%= Html.esc(status == null ? "" : status.toLowerCase()) %>"><%= Html.esc(status == null ? "-" : status) %></span></td>
          <td>
            <% if ("CONFIRMED".equals(status)) { %>
            <form method="post" action="<%= ctx %>/doctor"
                  onsubmit="return confirm('Mark appointment #<%= appointmentId %> completed?');">
              <input type="hidden" name="appointment_id" value="<%= appointmentId %>">
              <input type="hidden" name="doctor_id" value="<%= Html.esc(selectedDoctorId) %>">
              <input type="hidden" name="date" value="<%= Html.esc(selectedDate) %>">
              <button type="submit" class="btn-sm">Mark completed</button>
            </form>
            <% } %>
          </td>
        </tr>
      <% } %>
      </tbody>
    </table>
  </div>
  <% } %>
</div></div>
</body>
</html>
