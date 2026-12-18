<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.*, medibook.Html, medibook.Doctor, medibook.Config" %>
<%
    // Opened directly? Go through the servlet first.
    if (request.getAttribute("loaded") == null) {
        response.sendRedirect(request.getContextPath() + "/doctors");
        return;
    }
    String ctx = request.getContextPath();
    List<Doctor> doctors = (List<Doctor>) request.getAttribute("doctors");
    Collection<String> specialties = (Collection<String>) request.getAttribute("specialties");
    String selected = (String) request.getAttribute("selectedSpecialty");
%>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Doctors - <%= Html.esc(Config.CLINIC_NAME) %></title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 860px; margin: 2rem auto; padding: 0 1rem; color: #1a2233; }
    h1 { margin-bottom: .25rem; }
    .top { display: flex; justify-content: space-between; align-items: center; }
    form.filter { margin: 1rem 0; display: flex; gap: .5rem; align-items: center; flex-wrap: wrap; }
    select, button { padding: .45rem .7rem; font-size: 1rem; }
    table { border-collapse: collapse; width: 100%; }
    th, td { text-align: left; padding: .6rem .5rem; border-bottom: 1px solid #dde3ee; }
    th { background: #f3f6fb; }
    a.btn { background: #1f4fd8; color: #fff; padding: .35rem .8rem; border-radius: 6px; text-decoration: none; }
    .empty { color: #667; padding: 1rem 0; }
  </style>
</head>
<body>
  <div class="top">
    <h1>Our doctors</h1>
    <span><a href="<%= ctx %>/my-appointments">My appointments</a> &nbsp;&middot;&nbsp; <a href="<%= ctx %>/doctor">Doctor Dashboard</a> &nbsp;&middot;&nbsp; <a href="<%= ctx %>/logout">Log out</a></span>
  </div>
  <p>Choose a doctor to see free appointment slots.</p>

  <form class="filter" method="get" action="<%= ctx %>/doctors">
    <label for="specialty">Specialty:</label>
    <select name="specialty" id="specialty">
      <option value="">All specialties</option>
      <% for (String sp : specialties) { %>
        <option value="<%= Html.esc(sp) %>"<%= sp.equals(selected) ? " selected" : "" %>><%= Html.esc(sp) %></option>
      <% } %>
    </select>
    <button type="submit">Filter</button>
  </form>

  <% if (doctors.isEmpty()) { %>
    <p class="empty">No doctors found for this specialty.</p>
  <% } else { %>
    <table>
      <thead><tr><th>Name</th><th>Specialty</th><th>Room</th><th>Fee</th><th></th></tr></thead>
      <tbody>
        <% for (Doctor d : doctors) { %>
          <tr>
            <td><%= Html.esc(d.getName()) %></td>
            <td><%= Html.esc(d.getSpecialty()) %></td>
            <td><%= Html.esc(d.getRoom()) %></td>
            <td><%= Html.esc(d.getFeeDisplay()) %></td>
            <td><a class="btn" href="<%= ctx %>/slots?doctor_id=<%= d.getDoctorId() %>">View slots</a></td>
          </tr>
        <% } %>
      </tbody>
    </table>
  <% } %>
</body>
</html>
