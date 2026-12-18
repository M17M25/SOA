<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.*, medibook.Html, medibook.Config, medibook.Doctor, medibook.Slot" %>
<%
    String ctx = request.getContextPath();
    Doctor doctor = (Doctor) request.getAttribute("doctor");
    Integer appointmentId = (Integer) request.getAttribute("appointmentId");
    // Opened directly? Back to the list.
    if (doctor == null || appointmentId == null) {
        response.sendRedirect(ctx + "/my-appointments");
        return;
    }
    Map<String, List<Slot>> byDate = (Map<String, List<Slot>>) request.getAttribute("slotsByDate");
    String currentWhen = (String) request.getAttribute("currentWhen");
%>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Reschedule - <%= Html.esc(Config.CLINIC_NAME) %></title>
  <link rel="stylesheet" href="<%= ctx %>/css/style.css">
</head>
<body>
<div class="wrap wide"><div class="card">
  <h1>Reschedule appointment #<%= appointmentId %></h1>
  <p class="who">
    <strong><%= Html.esc(doctor.getName()) %></strong> &middot; Room <%= Html.esc(doctor.getRoom()) %>
    <% if (currentWhen != null && !currentWhen.isEmpty()) { %>
      <br>Current time: <%= Html.esc(currentWhen) %>
    <% } %>
  </p>

  <% if (byDate == null || byDate.isEmpty()) { %>
    <p class="empty-note">No other free slots for this doctor right now.</p>
  <% } else { %>
    <p class="sub">Pick your new time:</p>
    <% for (Map.Entry<String, List<Slot>> e : byDate.entrySet()) { %>
      <div class="daygroup"><%= Html.esc(e.getKey()) %></div>
      <div class="slotrow">
        <% for (Slot s : e.getValue()) { %>
          <form method="post" action="<%= ctx %>/reschedule">
            <input type="hidden" name="appointment_id" value="<%= appointmentId %>">
            <input type="hidden" name="new_slot_id" value="<%= s.getSlotId() %>">
            <button type="submit" class="slotpick"><%= Html.esc(s.getTimeDisplay()) %></button>
          </form>
        <% } %>
      </div>
    <% } %>
  <% } %>

  <a class="btn-link" href="<%= ctx %>/my-appointments">&larr; Back to my appointments</a>
</div></div>
</body>
</html>
