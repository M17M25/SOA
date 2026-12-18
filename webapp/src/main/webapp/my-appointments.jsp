<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="java.util.*, medibook.Html, medibook.Config, medibook.AppointmentRow" %>
<%
    String ctx = request.getContextPath();
    List<AppointmentRow> rows = (List<AppointmentRow>) request.getAttribute("rows");
    // Opened directly? Go through the servlet first.
    if (rows == null) {
        response.sendRedirect(ctx + "/my-appointments");
        return;
    }
    String flash = (String) request.getAttribute("flash");
    String flashType = (String) request.getAttribute("flashType");
%>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>My appointments - <%= Html.esc(Config.CLINIC_NAME) %></title>
  <link rel="stylesheet" href="<%= ctx %>/css/style.css">
</head>
<body>
<div class="wrap xwide"><div class="card">
  <div class="topbar">
    <h1>My appointments</h1>
    <span><a href="<%= ctx %>/doctors">Book new</a> &middot; <a href="<%= ctx %>/doctor">Doctor Dashboard</a> &middot; <a href="<%= ctx %>/logout">Log out</a></span>
  </div>

  <% if (flash != null) { %>
    <div class="alert <%= "info".equals(flashType) ? "info" : "ok" %>"><%= Html.esc(flash) %></div>
  <% } %>

  <% if (rows.isEmpty()) { %>
    <p class="empty-note">You have no appointments yet. <a href="<%= ctx %>/doctors">Book one now</a>.</p>
  <% } else { %>
  <div class="scroll">
    <table class="list">
      <thead>
        <tr><th>#</th><th>Doctor</th><th>Room</th><th>Date</th><th>Time</th><th>Reason</th><th>Status</th><th></th></tr>
      </thead>
      <tbody>
      <% for (AppointmentRow a : rows) { %>
        <tr>
          <td><%= a.getAppointmentId() %></td>
          <td><%= Html.esc(a.getDoctorName()) %></td>
          <td><%= Html.esc(a.getRoom()) %></td>
          <td><%= Html.esc(a.getDate()) %></td>
          <td><%= Html.esc(a.getTime()) %></td>
          <td><%= Html.esc(a.getReason()) %></td>
          <td><span class="badge <%= Html.esc(a.getStatusClass()) %>"><%= Html.esc(a.getStatus()) %></span></td>
          <td>
            <% if (a.isActionable()) { %>
            <div class="actions">
              <a class="btn-sm" href="<%= ctx %>/reschedule?appointment_id=<%= a.getAppointmentId() %>">Reschedule</a>
              <form method="post" action="<%= ctx %>/cancel"
                    onsubmit="return confirm('Cancel appointment #<%= a.getAppointmentId() %>?');">
                <input type="hidden" name="appointment_id" value="<%= a.getAppointmentId() %>">
                <button type="submit" class="btn-sm btn-danger">Cancel</button>
              </form>
            </div>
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
