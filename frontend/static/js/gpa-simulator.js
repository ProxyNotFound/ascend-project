const courseSelect = document.querySelector("#gpa-courses");
const gradeFields = document.querySelector("#gpa-course-grades");
const gradeChoicesElement = document.querySelector("#gpa-grade-choices");

if (courseSelect && gradeFields && gradeChoicesElement) {
  const gradeChoices = JSON.parse(gradeChoicesElement.textContent);

  function renderGradeFields() {
    const selected = [...courseSelect.selectedOptions];
    const currentGrades = new Map(
      [...gradeFields.querySelectorAll("select")].map((select) => [
        select.dataset.courseId,
        select.value,
      ]),
    );

    gradeFields.replaceChildren();
    selected.forEach((course) => {
      const wrapper = document.createElement("div");
      const label = document.createElement("label");
      const select = document.createElement("select");
      const selectId = `grade-${course.value}`;

      label.htmlFor = selectId;
      label.textContent = `Nilai simulasi — ${course.textContent}`;
      select.id = selectId;
      select.name = `grade_${course.value}`;
      select.dataset.courseId = course.value;

      gradeChoices.forEach(([value, name]) => {
        const option = document.createElement("option");
        option.value = value;
        option.textContent = name;
        select.append(option);
      });

      const selectedGrade = currentGrades.get(course.value) || course.dataset.grade;
      if (selectedGrade) select.value = selectedGrade;
      wrapper.append(label, select);
      gradeFields.append(wrapper);
    });
  }

  courseSelect.addEventListener("change", renderGradeFields);
  renderGradeFields();
}
