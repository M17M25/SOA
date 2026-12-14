<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.*, medibook.Html, medibook.Doctor, medibook.Slot, medibook.Config" %>
<%
    // Opened directly without a doctor? Back to the doctor list.
    if (request.getAttribute("doctor") == null) {
        response.sendRedirect(request.getContextPath() + "/doctors");
        return;
    }
    String ctx = request.getContextPath();
    Doctor doctor = (Doctor) request.getAttribute("doctor");
    Map<String, List<Slot>> byDate = (Map<String, List<Slot>>) request.getAttribute("slotsByDate");
    String selectedDate = (String) request.getAttribute("selectedDate");
%>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Available slots - <%= Html.esc(Config.CLINIC_NAME) %></title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 860px; margin: 2rem auto; padding: 0 1rem; color: #1a2233; }
    .meta { color: #556; margin-top: 0; }
    h2 { margin: 1.5rem 0 .5rem; border-bottom: 1px solid #dde3ee; padding-bottom: .25rem; }
    .slots { display: flex; flex-wrap: wrap; gap: .5rem; }
    a.slot { background: #e8f0ff; color: #1f4fd8; padding: .5rem .9rem; border-radius: 6px; text-decoration: none; font-weight: 600; }
    a.slot:hover { background: #1f4fd8; color: #fff; }
    form { margin: 1rem 0; display: flex; gap: .5rem; align-items: center; flex-wrap: wrap; }
    input, button { padding: .4rem .6rem; font-size: 1rem; }
    .empty { color: #667; }
  </style>
</head>
<body>
  <p><a href="<%= ctx %>/doctors">&larr; All doctors</a></p>
  <h1><%= Html.esc(doctor.getName()) %></h1>
  <p class="meta">
    <%= Html.esc(doctor.getSpecialty()) %> &middot; Room <%= Html.esc(doctor.getRoom()) %>
    &middot; Consultation fee <%= Html.esc(doctor.getFeeDisplay()) %>
  </p>

  <form method="get" action="<%= ctx %>/slots">
    <input type="hidden" name="doctor_id" value="<%= doctor.getDoctorId() %>">
    <label for="date">Date:</label>
    <input type="date" id="date" name="date" value="<%= Html.esc(selectedDate) %>">
    <button type="submit">Filter</button>
    <% if (selectedDate != null && !selectedDate.isEmpty()) { %>
      <a href="<%= ctx %>/slots?doctor_id=<%= doctor.getDoctorId() %>">Show all dates</a>
    <% } %>
  </form>

  <% if (byDate.isEmpty()) { %>
    <p class="empty">No free slots right now.</p>
  <% } else { %>
    <% for (Map.Entry<String, List<Slot>> entry : byDate.entrySet()) { %>
      <h2><%= Html.esc(entry.getKey()) %></h2>
      <div class="slots">
        <% for (Slot s : entry.getValue()) { %>
          <%-- /quote (QuoteServlet + book.jsp) is built in Phase 2 --%>
          <a class="slot" href="<%= ctx %>/quote?doctor_id=<%= doctor.getDoctorId() %>&slot_id=<%= s.getSlotId() %>"><%= Html.esc(s.getTimeDisplay()) %></a>
        <% } %>
      </div>
    <% } %>
  <% } %>
</body>
</html>
