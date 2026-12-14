<%@ page contentType="text/html;charset=UTF-8" language="java" %>
<%@ page import="medibook.Html, medibook.Config" %>
<%
    String ctx = request.getContextPath();
    String selPlan = request.getAttribute("plan") == null ? "" : request.getAttribute("plan").toString();
%>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title><%= Html.esc(Config.CLINIC_NAME) %> · Register</title>
  <link rel="stylesheet" href="<%= ctx %>/css/style.css">
</head>
<body>
<div class="wrap"><div class="card">
  <h1>Create account</h1>
  <p class="sub">Register as a <%= Html.esc(Config.CLINIC_NAME) %> patient</p>

  <% if (request.getAttribute("error") != null) { %>
    <div class="alert err"><%= Html.esc(request.getAttribute("error")) %></div>
  <% } %>

  <form method="post" action="<%= ctx %>/register">
    <label for="name">Full name</label>
    <input id="name" name="name" type="text" required
           value="<%= Html.esc(request.getAttribute("name")) %>">

    <label for="email">Email</label>
    <input id="email" name="email" type="email" required
           value="<%= Html.esc(request.getAttribute("email")) %>">

    <label for="phone">Phone</label>
    <input id="phone" name="phone" type="tel" required pattern="01[0-9]{9}" maxlength="11"
           placeholder="01xxxxxxxxx"
           value="<%= Html.esc(request.getAttribute("phone")) %>">
    <div class="hint">11 digits, starts with 01</div>

    <label for="password">Password</label>
    <input id="password" name="password" type="password" required minlength="6">
    <div class="hint">At least 6 characters</div>

    <label for="plan">Insurance plan</label>
    <select id="plan" name="plan">
      <option value="" <%= selPlan.isEmpty() ? "selected" : "" %>>None</option>
      <% for (String code : Config.PLAN_CODES) { %>
        <option value="<%= code %>" <%= code.equals(selPlan) ? "selected" : "" %>><%= code %></option>
      <% } %>
    </select>

    <button type="submit">Register</button>
  </form>
  <div class="foot">Already registered? <a href="<%= ctx %>/login.jsp">Log in</a></div>
</div></div>
</body>
</html>
