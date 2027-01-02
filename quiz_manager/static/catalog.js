/* Cấp độ và chủ đề: điền vào ô lọc và form câu hỏi, thêm và xoá trong panel bên phải. */

const CATALOGS = [
  { key: "level", url: "/api/levels", title: "cấp độ", all: "Mọi cấp độ", choose: "Chọn cấp độ" },
  { key: "topic", url: "/api/topics", title: "chủ đề", all: "Mọi chủ đề", choose: "Chọn chủ đề" },
];

function loadCatalogs() {
  return $.when(...CATALOGS.map(loadCatalog));
}

function loadCatalog(catalog) {
  return $.get(catalog.url)
    .done(function (result) {
      const names = result.items.map((item) => item.name);
      fillSelect($(`#${catalog.key}`), catalog.choose, names);
      fillSelect($(`#filter-${catalog.key}`), catalog.all, names);
      $(`#${catalog.key}-list`).empty().append(result.items.map((item) => makeCatalogItem(catalog, item)));
    })
    .fail((xhr) => showCatalogMessage(readError(xhr).message, "danger"));
}

/* Giữ nguyên lựa chọn đang có. Lựa chọn đó vừa bị xoá thì quay về dòng đầu. */
function fillSelect($select, firstLabel, names) {
  const selected = $select.val();
  $select.empty().append(new Option(firstLabel, ""), names.map((name) => new Option(name, name)));
  $select.val(names.includes(selected) ? selected : "");
  if (selected && $select.val() !== selected) $select.trigger("change");
}

function makeCatalogItem(catalog, item) {
  const $delete = $('<button type="button" class="btn btn-delete btn-sm"></button>')
    .append(makeIcon("trash"), " Xoá")
    .attr("aria-label", `Xoá ${catalog.title} ${item.name}`)
    .on("click", function () {
      askToDelete(`Xoá ${catalog.title} này?`, item.name, () => deleteCatalogItem(catalog, item));
    });
  return $('<li class="list-group-item d-flex align-items-center justify-content-between gap-2"></li>')
    .append($('<span class="question-text"></span>').text(item.name), $delete);
}

/* Báo ngay trong panel, cạnh chỗ đang thao tác, thay vì dùng toast. */
function showCatalogMessage(text, type) {
  $("#catalog-message").empty().append($(`<div class="alert alert-${type} py-2"></div>`).text(text));
}

function addCatalogItem(catalog, $form) {
  const $input = $form.find("input");
  const $button = $form.find("button");
  const name = $input.val().trim();
  if (!name) {
    $input.trigger("focus");
    return;
  }
  if ($button.prop("disabled")) return;
  setBusy($button, true);

  callApi("POST", catalog.url, { name: name })
    .done(function (item) {
      $input.val("");
      showCatalogMessage(`Đã thêm ${catalog.title} ${item.name}.`, "success");
      loadCatalog(catalog);
    })
    .fail((xhr) => showCatalogMessage(readError(xhr).message, "danger"))
    .always(function () {
      setBusy($button, false);
      $input.trigger("focus");
    });
}

function deleteCatalogItem(catalog, item) {
  callApi("DELETE", `${catalog.url}/${item.id}`)
    .done(() => showCatalogMessage(`Đã xoá ${catalog.title} ${item.name}.`, "success"))
    .fail((xhr) => showCatalogMessage(readError(xhr).message, "danger"))
    .always(function () {
      loadCatalog(catalog);
      $(`#${catalog.key}-form input`).trigger("focus");
    });
}

$(function () {
  for (const catalog of CATALOGS) {
    $(`#${catalog.key}-form`).on("submit", function (event) {
      event.preventDefault();
      addCatalogItem(catalog, $(this));
    });
  }
  // Khoá phần trang phía sau khi panel mở. Bootstrap tự giữ phím Tab trong panel,
  // nhưng thôi giữ sau khi hộp hỏi xoá mở chồng lên rồi đóng lại.
  $("#catalog-panel")
    .on("show.bs.offcanvas", () => $(".page").prop("inert", true))
    .on("hide.bs.offcanvas", () => $(".page").prop("inert", false))
    .on("hidden.bs.offcanvas", () => $("#catalog-message").empty());

  loadCatalogs();
});
