<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="medibook.Html, medibook.Config" %>
<%
    String msg = request.getParameter("msg");
    String ctx = request.getContextPath();
%>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title><%= Html.esc(Config.CLINIC_NAME) %> · Login</title>
  <link rel="stylesheet" href="<%= ctx %>/css/style.css">
</head>
<body>
<div class="wrap"><div class="card">
  <h1><%= Html.esc(Config.CLINIC_NAME) %></h1>
  <p class="sub">Log in to book your appointment</p>

  <% if (request.getAttribute("error") != null) { %>
    <div class="alert err"><%= Html.esc(request.getAttribute("error")) %></div>
  <% } else if ("registered".equals(msg)) { %>
    <div class="alert ok">Registration successful. Please log in.</div>
  <% } else if ("auth".equals(msg)) { %>
    <div class="alert info">Please log in first.</div>
  <% } else if ("loggedout".equals(msg)) { %>
    <div class="alert info">You have been logged out.</div>
  <% } %>

  <form method="post" action="<%= ctx %>/login">
    <label for="email">Email</label>
    <input id="email" name="email" type="email" required
           value="<%= Html.esc(request.getAttribute("email")) %>">

    <label for="password">Password</label>
    <input id="password" name="password" type="password" required>

    <button type="submit">Log in</button>
  </form>
  <div class="foot">No account? <a href="<%= ctx %>/register.jsp">Register</a></div>
</div></div>
</body>
</html>
