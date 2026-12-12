// JavaScript nhẹ cho BOOKSHOP: xác nhận trước khi xóa và tự đóng thông báo thành công.
document.addEventListener("DOMContentLoaded", function () {
  // Form có thuộc tính data-confirm sẽ hỏi lại trước khi gửi (ví dụ: xóa sách, xóa đơn).
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (!window.confirm(form.getAttribute("data-confirm"))) {
        event.preventDefault();
      }
    });
  });

  // Thông báo thành công tự đóng sau 4 giây (thông báo lỗi được giữ lại để người dùng đọc).
  document.querySelectorAll(".alert-success").forEach(function (alertBox) {
    setTimeout(function () {
      if (window.bootstrap) {
        window.bootstrap.Alert.getOrCreateInstance(alertBox).close();
      }
    }, 4000);
  });
});
