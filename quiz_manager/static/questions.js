/* Danh sách câu hỏi: tải, lọc, chia trang, thêm, sửa, xoá. */

const PAGE_SIZE = 10;
const TYPING_DELAY = 300; // ms chờ người dùng gõ xong rồi mới tìm

let questions = []; // mọi câu khớp bộ lọc, API trả về một lần
let currentPage = 1;
let lastRequest = 0; // số thứ tự lần tải mới nhất, để bỏ qua kết quả cũ về muộn
let editingId = null; // câu đang sửa, null là đang thêm câu mới

// ---------- Tải và hiện danh sách ----------

function readFilters() {
  return {
    q: $("#filter-text").val().trim(),
    level: $("#filter-level").val(),
    topic: $("#filter-topic").val(),
  };
}

function isFiltering() {
  return Object.values(readFilters()).some(Boolean);
}

/* Tải lại danh sách theo bộ lọc. Có `savedId` thì mở trang chứa câu đó và làm sáng dòng của nó. */
function loadQuestions(savedId = null) {
  const request = ++lastRequest;
  $("#question-table").attr("aria-busy", "true");

  return $.get("/api/questions", readFilters())
    .done(function (result) {
      if (request !== lastRequest) return;
      questions = result.items;
      const savedIndex = questions.findIndex((question) => question.id === savedId);
      if (savedIndex >= 0) currentPage = Math.floor(savedIndex / PAGE_SIZE) + 1;
      showList(result.total_in_db);
      if (savedIndex >= 0) findRow(savedId).addClass("just-saved");
    })
    .fail(function (xhr) {
      if (request === lastRequest) showListError(readError(xhr));
    });
}

/* Chỉ hiện một trong bốn phần: đang tải, lỗi, trống, bảng. */
function showOnly(selector) {
  $("#list-loading, #list-error, #list-empty, #question-table").prop("hidden", true);
  $(selector).prop("hidden", false);
  $("#pagination").prop("hidden", selector !== "#question-table" || questions.length <= PAGE_SIZE);
}

function showListError(error) {
  $("#list-error .message").text(error.message);
  $("#list-error .hint").text(error.hint || "");
  $("#question-count").text("");
  showOnly("#list-error");
}

function showList(totalInDb) {
  const filtering = isFiltering();
  $("#question-count").text(filtering ? `${questions.length} trong ${totalInDb} câu` : `${questions.length} câu`);
  $(".clear-filters").prop("hidden", !filtering);

  if (questions.length === 0) {
    $("#list-empty .message").text(
      totalInDb === 0
        ? "Chưa có câu hỏi nào. Bấm “Thêm câu hỏi” để bắt đầu."
        : "Không có câu hỏi nào khớp với bộ lọc."
    );
    showOnly("#list-empty");
    return;
  }
  showPage(currentPage);
  showOnly("#question-table");
}

function showPage(page) {
  const pageCount = Math.ceil(questions.length / PAGE_SIZE);
  currentPage = Math.min(Math.max(page, 1), pageCount); // xoá hết câu ở trang cuối thì lùi về trang trước

  const start = (currentPage - 1) * PAGE_SIZE;
  const rows = questions.slice(start, start + PAGE_SIZE).map(makeRow);
  $("#question-rows").empty().append(rows);
  $("#question-table").attr("aria-busy", "false");
  showPagination(pageCount);
}

function makeRow(question) {
  const template = document.getElementById("question-row");
  const $row = $(template.content.firstElementChild.cloneNode(true));
  $row.attr("data-id", question.id);
  $row.find(".level-badge").text(question.level).attr("data-level", question.level);
  $row.find(".cell-topic").text(question.topic);
  $row.find(".cell-question").text(question.question_text);
  $row.find(".cell-answer").text(question.correct_text);
  $row.find(".edit-question").attr("aria-label", `Sửa: ${question.question_text}`);
  $row.find(".delete-question").attr("aria-label", `Xoá: ${question.question_text}`);
  return $row;
}

function findRow(id) {
  return $(`#question-rows tr[data-id="${id}"]`);
}

// ---------- Chuyển trang ----------

/* Trang đầu, trang cuối và các trang cạnh trang đang xem. `null` là chỗ hiện dấu "…". */
function listPageNumbers(pageCount) {
  const pages = [];
  for (let page = 1; page <= pageCount; page++) {
    if (page === 1 || page === pageCount || Math.abs(page - currentPage) <= 1) {
      pages.push(page);
    } else if (pages.at(-1) !== null) {
      pages.push(null);
    }
  }
  return pages;
}

function makePageItem($content, page, label) {
  const $button = $('<button type="button" class="page-link"></button>')
    .append($content)
    .attr({ "data-page": page, "aria-label": label });
  return $('<li class="page-item"></li>').append($button);
}

function showPagination(pageCount) {
  const $previous = makePageItem(makeIcon("chevron-left"), currentPage - 1, "Trang trước");
  const $next = makePageItem(makeIcon("chevron-right"), currentPage + 1, "Trang sau");
  if (currentPage === 1) $previous.addClass("disabled").find("button").prop("disabled", true);
  if (currentPage === pageCount) $next.addClass("disabled").find("button").prop("disabled", true);

  const numbers = listPageNumbers(pageCount).map(function (page) {
    if (page === null) return $('<li class="page-item disabled" aria-hidden="true"><span class="page-link">…</span></li>');
    const $item = makePageItem(document.createTextNode(page), page, `Trang ${page}`);
    if (page === currentPage) $item.addClass("active").find("button").attr("aria-current", "page");
    return $item;
  });
  $("#pagination ul").empty().append($previous, numbers, $next);
}

function goToPage(page) {
  showPage(page);
  // Các nút vừa được vẽ lại, nên trả con trỏ bàn phím về trang đang xem
  $('#pagination [aria-current="page"]').trigger("focus");
  const list = document.getElementById("question-list");
  if (list.getBoundingClientRect().top < 0) list.scrollIntoView();
}

// ---------- Form thêm và sửa ----------

function openQuestionForm(id) {
  // Tải lại cấp độ và chủ đề, phòng khi tab khác vừa thêm
  const requests = [loadCatalogs()];
  if (id) requests.push($.get(`/api/questions/${id}`));

  $.when(...requests)
    .done(function (_catalogs, response) {
      fillQuestionForm(id ? response[0] : null);
      bootstrap.Modal.getOrCreateInstance("#question-modal").show();
    })
    .fail(function (xhr) {
      showToast(readError(xhr).message, "danger");
      loadQuestions();
    });
}

function fillQuestionForm(question) {
  const form = document.getElementById("question-form");
  form.reset();
  clearFormErrors();
  editingId = question ? question.id : null;
  $("#question-modal-title").text(question ? "Sửa câu hỏi" : "Thêm câu hỏi");

  // Câu mới lấy sẵn cấp và chủ đề đang lọc
  const values = question || { level: $("#filter-level").val(), topic: $("#filter-topic").val() };
  for (const name of ["level", "topic", "question_text", "option_1", "option_2", "option_3", "option_4"]) {
    form.elements[name].value = values[name] || "";
  }
  form.elements.correct_index.value = values.correct_index || "";
}

function readQuestionForm() {
  const data = Object.fromEntries(new FormData(document.getElementById("question-form")));
  data.correct_index = Number(data.correct_index || 0); // chưa chọn đáp án đúng thì gửi 0, server sẽ báo lỗi
  return data;
}

function clearFormErrors() {
  $("#form-error").prop("hidden", true).text("");
  $("#question-form [id^='error-']").text("");
  $("#question-form .is-invalid").removeClass("is-invalid").attr("aria-invalid", "false").each(function () {
    linkError(this, false);
  });
}

/* Nối ô nhập với dòng báo lỗi của nó để trình đọc màn hình đọc được, hết lỗi thì gỡ ra. */
function linkError(input, shown) {
  const errorId = `error-${input.name}`;
  const ids = ($(input).attr("aria-describedby") || "").split(" ").filter((id) => id && id !== errorId);
  if (shown) ids.push(errorId);
  $(input).attr("aria-describedby", ids.join(" ") || null);
}

function showFormErrors(error) {
  if (!error.fields) {
    $("#form-error").text([error.message, error.hint].filter(Boolean).join(" ")).prop("hidden", false);
    document.getElementById("form-error").scrollIntoView({ block: "nearest" });
    return;
  }
  for (const [name, message] of Object.entries(error.fields)) {
    $(`#error-${name}`).text(message);
    $(`#${name}`).addClass("is-invalid").attr("aria-invalid", "true").each(function () {
      linkError(this, true);
    });
  }
  // Đưa con trỏ tới ô sai đầu tiên. Lỗi chung của 4 đáp án thì tới nhóm đáp án.
  const $firstWrong = $("#question-form .is-invalid").first();
  const fallback = error.fields.correct_index ? '[name="correct_index"]' : "#option_1";
  ($firstWrong.length ? $firstWrong : $(fallback).first()).trigger("focus");
}

function saveQuestion() {
  const $button = $("#question-form [type='submit']");
  if ($button.prop("disabled")) return;
  const isNew = editingId === null;
  clearFormErrors();
  setBusy($button, true);

  callApi(isNew ? "POST" : "PUT", isNew ? "/api/questions" : `/api/questions/${editingId}`, readQuestionForm())
    .done(function (question) {
      // Đợi modal đóng hẳn rồi mới báo, vì lúc modal còn mở thì dễ bỏ sót toast
      $("#question-modal").one("hidden.bs.modal", () => showSavedQuestion(question, isNew));
      bootstrap.Modal.getInstance("#question-modal").hide();
    })
    .fail((xhr) => showFormErrors(readError(xhr)))
    .always(() => setBusy($button, false));
}

function showSavedQuestion(question, isNew) {
  loadQuestions(question.id).done(function () {
    const $row = findRow(question.id);
    const text = isNew ? "Đã thêm câu hỏi." : "Đã lưu câu hỏi.";
    showToast($row.length ? text : `${text} Câu này không khớp bộ lọc nên không hiện trong danh sách.`);
    ($row.length ? $row.find(".edit-question") : $("#add-question")).trigger("focus");
  });
}

// ---------- Xoá ----------

function deleteQuestion(id) {
  callApi("DELETE", `/api/questions/${id}`)
    .done(() => showToast("Đã xoá câu hỏi."))
    .fail((xhr) => showToast(readError(xhr).message, "danger"))
    .always(function () {
      loadQuestions();
      $("#add-question").trigger("focus"); // dòng vừa xoá không còn để trả con trỏ bàn phím về
    });
}

// ---------- Gắn sự kiện ----------

$(function () {
  let typingTimer;

  function applyFilters() {
    clearTimeout(typingTimer);
    currentPage = 1;
    loadQuestions();
  }

  $("#filter-text").on("input", function () {
    clearTimeout(typingTimer);
    typingTimer = setTimeout(applyFilters, TYPING_DELAY);
  });
  $("#filter-level, #filter-topic").on("change", applyFilters);
  $("#filter-form").on("submit", function (event) {
    event.preventDefault();
    applyFilters();
  });
  $(".clear-filters").on("click", function () {
    $("#filter-text, #filter-level, #filter-topic").val("");
    applyFilters();
    $("#filter-text").trigger("focus"); // nút vừa bấm sẽ ẩn đi
  });

  $("#pagination").on("click", "[data-page]", function () {
    goToPage(Number($(this).attr("data-page")));
  });

  $("#add-question").on("click", () => openQuestionForm(null));
  $("#question-rows").on("click", ".edit-question", function () {
    openQuestionForm(Number($(this).closest("tr").attr("data-id")));
  });
  $("#question-rows").on("click", ".delete-question", function () {
    const $row = $(this).closest("tr");
    const id = Number($row.attr("data-id"));
    askToDelete("Xoá câu hỏi này?", $row.find(".cell-question").text(), () => deleteQuestion(id));
  });

  $("#question-form").on("submit", function (event) {
    event.preventDefault();
    saveQuestion();
  });
  // Sửa ô nào thì bỏ lỗi của ô đó
  $("#question-form").on("input change", "input, select", function () {
    $(`#error-${this.name}`).text("");
    if (this.name.startsWith("option_")) $("#error-options").text("");
    if ($(this).hasClass("is-invalid")) {
      $(this).removeClass("is-invalid").attr("aria-invalid", "false");
      linkError(this, false);
    }
  });
  $("#question-modal").on("shown.bs.modal", () => $("#question_text").trigger("focus"));

  $("#retry").on("click", function () {
    showOnly("#list-loading");
    loadCatalogs();
    loadQuestions();
  });

  loadQuestions();
});
