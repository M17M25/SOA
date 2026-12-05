<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%-- Opened directly? Go through the servlet first. --%>
<c:if test="${empty requestScope.loaded}"><c:redirect url="/doctors"/></c:if>
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Doctors - MediBook</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 860px; margin: 2rem auto; padding: 0 1rem; color: #1a2233; }
    h1 { margin-bottom: .25rem; }
    form { margin: 1rem 0; display: flex; gap: .5rem; align-items: center; flex-wrap: wrap; }
    select, button { padding: .45rem .7rem; font-size: 1rem; }
    table { border-collapse: collapse; width: 100%; }
    th, td { text-align: left; padding: .6rem .5rem; border-bottom: 1px solid #dde3ee; }
    th { background: #f3f6fb; }
    a.btn { background: #1f4fd8; color: #fff; padding: .35rem .8rem; border-radius: 6px; text-decoration: none; }
    .empty { color: #667; padding: 1rem 0; }
  </style>
</head>
<body>
  <h1>Our doctors</h1>
  <p>Choose a doctor to see free appointment slots.</p>

  <form method="get" action="${pageContext.request.contextPath}/doctors">
    <label for="specialty">Specialty:</label>
    <select name="specialty" id="specialty">
      <option value="">All specialties</option>
      <c:forEach var="sp" items="${specialties}">
        <option value="${sp}" ${sp == selectedSpecialty ? 'selected' : ''}><c:out value="${sp}"/></option>
      </c:forEach>
    </select>
    <button type="submit">Filter</button>
  </form>

  <c:choose>
    <c:when test="${empty doctors}">
      <p class="empty">No doctors found for this specialty.</p>
    </c:when>
    <c:otherwise>
      <table>
        <thead><tr><th>Name</th><th>Specialty</th><th>Room</th><th>Fee</th><th></th></tr></thead>
        <tbody>
          <c:forEach var="d" items="${doctors}">
            <tr>
              <td><c:out value="${d.name}"/></td>
              <td><c:out value="${d.specialty}"/></td>
              <td><c:out value="${d.room}"/></td>
              <td><c:out value="${d.feeDisplay}"/></td>
              <td><a class="btn" href="${pageContext.request.contextPath}/slots?doctor_id=${d.doctorId}">View slots</a></td>
            </tr>
          </c:forEach>
        </tbody>
      </table>
    </c:otherwise>
  </c:choose>
</body>
</html>
