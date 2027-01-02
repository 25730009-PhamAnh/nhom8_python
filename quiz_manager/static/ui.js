/* Phần dùng chung cho cả trang: gọi API, đọc lỗi, toast và hộp hỏi trước khi xoá. */

function callApi(method, url, data) {
  return $.ajax({
    method: method,
    url: url,
    contentType: "application/json",
    data: data && JSON.stringify(data),
  });
}

/* Đổi một lần gọi API thất bại thành lời báo lỗi. `fields` là lỗi của từng ô trong form, nếu có. */
function readError(xhr) {
  if (xhr.status === 0) {
    return {
      message: "Không kết nối được Quiz Manager.",
      hint: "Kiểm tra terminal đang chạy lệnh python -m quiz_manager, rồi thử lại.",
    };
  }
  const body = xhr.responseJSON || {};
  return {
    message: body.error || "Có lỗi xảy ra, hãy thử lại.",
    hint: body.hint,
    fields: body.errors,
  };
}

function makeIcon(name) {
  return $(`<svg class="icon" aria-hidden="true"><use href="#icon-${name}"></use></svg>`);
}

/* type: "success" tự tắt sau vài giây, "danger" ở lại tới khi người dùng đóng. */
function showToast(text, type = "success") {
  const isError = type === "danger";
  const $toast = $('<div class="toast border-0" aria-atomic="true"></div>')
    .addClass(`text-bg-${type}`)
    .attr("role", isError ? "alert" : "status");
  const $text = $('<div class="toast-body"></div>')
    .append(makeIcon(isError ? "exclamation-triangle-fill" : "check-circle-fill"), " ", document.createTextNode(text));
  const $close = $('<button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Đóng"></button>');

  $toast.append($('<div class="d-flex"></div>').append($text, $close)).appendTo("#toasts");
  $toast.on("hidden.bs.toast", () => $toast.remove());
  new bootstrap.Toast($toast[0], { autohide: !isError, delay: 4000 }).show();
}

/* Khoá nút trong lúc chờ server, để bấm hai lần không gửi hai lần. */
function setBusy($button, busy) {
  $button.prop("disabled", busy);
  $button.find(".spinner-border").remove();
  if (busy) {
    $button.prepend('<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>');
  }
}

/* Mở hộp hỏi xoá. Bấm Xoá thì gọi `onConfirm` sau khi hộp đã đóng. */
function askToDelete(title, target, onConfirm) {
  const $modal = $("#delete-modal");
  let confirmed = false;

  $("#delete-modal-title").text(title);
  $modal.find(".delete-target").text(target);
  $("#confirm-delete").off("click").on("click", function () {
    confirmed = true;
    bootstrap.Modal.getInstance($modal[0]).hide();
  });
  $modal.off("hidden.bs.modal").one("hidden.bs.modal", function () {
    if (confirmed) onConfirm();
  });
  bootstrap.Modal.getOrCreateInstance($modal[0]).show();
}
