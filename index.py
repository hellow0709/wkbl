from flask import Flask, request, render_template_string, jsonify
from urllib.parse import urlencode, unquote
import requests
import json
from bs4 import BeautifulSoup

app = Flask(__name__)

HTML_TEMPLATE = """
<!doctype html>
<html lang="ko">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>WKBL URL 생성기</title>

    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css"
          rel="stylesheet">

    <style>
        body {
            background-color: #f8f9fa;
        }

        .card {
            border-radius: 1rem;
        }

        .copy-btn {
            min-width: 80px;
        }

        #url_textarea {
            resize: none;
            overflow-wrap: anywhere;
        }

        #toast-container {
            position: fixed;
            bottom: 1rem;
            right: 1rem;
            z-index: 1055;
        }

        #loading_box {
            text-align: center;
            font-size: 14px;
            color: #6c757d;
        }

        .progress {
            height: 5px;
        }

        .fade-in {
            animation: fadeIn 0.2s ease-in-out;
        }

        @keyframes fadeIn {
            from {
                opacity: 0;
                transform: translateY(5px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }

        @media (max-width: 576px) {
            .copy-btn {
                width: 100%;
                margin-top: 0.5rem;
            }
        }
    </style>
</head>

<body>

<div class="container py-5">
    <div class="row justify-content-center">
        <div class="col-md-6 col-sm-10">
            <div class="card shadow-sm">
                <div class="card-body p-4">

                    <h3 class="card-title text-center mb-4">
                        WKBL URL 생성기
                    </h3>

                    <form id="generate_form" class="mb-4">

                        <div class="mb-3">
                            <label class="form-label">아이디</label>

                            <input type="text"
                                   class="form-control"
                                   name="user_id"
                                   placeholder="아이디 입력"
                                   autocomplete="username"
                                   required>
                        </div>

                        <div class="mb-3">
                            <label class="form-label">비밀번호</label>

                            <input type="password"
                                   class="form-control"
                                   name="user_pwd"
                                   placeholder="비밀번호 입력"
                                   autocomplete="current-password"
                                   required>
                        </div>

                        <div class="d-grid">
                            <button type="submit"
                                    id="generate_btn"
                                    class="btn btn-primary btn-lg">

                                <span id="btn_spinner"
                                      class="spinner-border spinner-border-sm me-2 d-none">
                                </span>

                                <span id="btn_text">생성</span>

                            </button>
                        </div>

                    </form>

                    <!-- 로딩 표시 -->
                    <div id="loading_box" class="d-none mb-4">

                        <div class="progress mb-2">
                            <div class="progress-bar
                                        progress-bar-striped
                                        progress-bar-animated"
                                 style="width: 100%;">
                            </div>
                        </div>

                        <div id="loading_text">
                            WKBL 서버에 연결하는 중...
                        </div>

                        <div id="elapsed_time" class="mt-1">
                            0.0초 경과
                        </div>

                    </div>

                    <!-- 오류 표시 -->
                    <div id="error_box"
                         class="alert alert-danger d-none"
                         role="alert">
                    </div>

                    <!-- 결과 표시 -->
                    <div id="result_box" class="mb-3 d-none">

                        <label class="form-label">
                            생성된 URL
                        </label>

                        <textarea id="url_textarea"
                                  class="form-control mb-2"
                                  rows="4"
                                  readonly></textarea>

                        <button class="btn btn-outline-secondary copy-btn"
                                onclick="copyURL()">
                            복사
                        </button>

                        <a id="open_url"
                           href="#"
                           target="_blank"
                           rel="noopener noreferrer"
                           class="btn btn-outline-primary ms-2">
                            접속
                        </a>

                        <div id="success_time"
                             class="text-success small mt-3">
                        </div>

                    </div>

                </div>
            </div>
        </div>
    </div>
</div>

<div id="toast-container"></div>

<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js">
</script>

<script>

const form = document.getElementById("generate_form");
const generateBtn = document.getElementById("generate_btn");
const btnSpinner = document.getElementById("btn_spinner");
const btnText = document.getElementById("btn_text");

const loadingBox = document.getElementById("loading_box");
const loadingText = document.getElementById("loading_text");
const elapsedTime = document.getElementById("elapsed_time");

const errorBox = document.getElementById("error_box");
const resultBox = document.getElementById("result_box");
const urlTextarea = document.getElementById("url_textarea");

const openURL = document.getElementById("open_url");
const successTime = document.getElementById("success_time");

let isLoading = false;

form.addEventListener("submit", async function(event) {

    // 페이지 새로고침 방지
    event.preventDefault();

    // 중복 요청 방지
    if (isLoading) return;

    isLoading = true;

    const startTime = performance.now();

    errorBox.classList.add("d-none");
    resultBox.classList.add("d-none");

    generateBtn.disabled = true;
    btnSpinner.classList.remove("d-none");
    btnText.textContent = "생성 중...";

    loadingBox.classList.remove("d-none");
    loadingText.textContent = "WKBL 서버에 요청 중...";
    elapsedTime.textContent = "0.0초 경과";

    // 실시간 경과 시간 표시
    const timer = setInterval(() => {

        const seconds = (performance.now() - startTime) / 1000;

        elapsedTime.textContent = seconds.toFixed(1) + "초 경과";

    }, 100);

    try {

        const formData = new FormData(form);

        const response = await fetch("/api/generate", {
            method: "POST",
            body: formData,
            cache: "no-store"
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(
                data.error || "URL 생성에 실패했습니다."
            );
        }

        const totalTime = (
            (performance.now() - startTime) / 1000
        ).toFixed(2);

        urlTextarea.value = data.url;
        openURL.href = data.url;

        successTime.textContent =
            "URL 생성 완료 · " + totalTime + "초 소요";

        resultBox.classList.remove("d-none");
        resultBox.classList.add("fade-in");

        showToast("URL 생성이 완료되었습니다!");

    } catch (err) {

        errorBox.textContent = err.message;
        errorBox.classList.remove("d-none");

    } finally {

        clearInterval(timer);

        isLoading = false;

        generateBtn.disabled = false;
        btnSpinner.classList.add("d-none");
        btnText.textContent = "생성";

        loadingBox.classList.add("d-none");

    }
});


async function copyURL() {

    try {

        if (navigator.clipboard && window.isSecureContext) {

            await navigator.clipboard.writeText(
                urlTextarea.value
            );

        } else {

            urlTextarea.select();
            urlTextarea.setSelectionRange(0, 99999);

            if (!document.execCommand("copy")) {
                throw new Error("복사 실패");
            }

        }

        showToast("URL이 클립보드에 복사되었습니다!");

    } catch (err) {

        showToast("복사 중 오류 발생");

    }
}


function showToast(message) {

    const toastEl = document.createElement("div");

    toastEl.className =
        "toast align-items-center text-bg-primary border-0";

    toastEl.setAttribute("role", "alert");

    toastEl.innerHTML = `
        <div class="d-flex">
            <div class="toast-body"></div>
            <button type="button"
                    class="btn-close btn-close-white me-2 m-auto"
                    data-bs-dismiss="toast">
            </button>
        </div>
    `;

    toastEl.querySelector(".toast-body").textContent = message;

    document.getElementById("toast-container").appendChild(toastEl);

    new bootstrap.Toast(toastEl, {
        delay: 2000
    }).show();

    toastEl.addEventListener("hidden.bs.toast", () => {
        toastEl.remove();
    });

}

</script>

</body>
</html>
"""


@app.route("/", methods=["GET"])
def index():

    return render_template_string(HTML_TEMPLATE)


@app.route("/api/generate", methods=["POST"])
def generate():

    user_id = request.form.get("user_id", "").strip()
    user_pwd = request.form.get("user_pwd", "")

    def result(success, **kwargs):

        response = jsonify({
            "success": success,
            **kwargs
        })

        response.headers["Cache-Control"] = "no-store"

        return response

    if not user_id or not user_pwd:

        return result(
            False,
            error="아이디와 비밀번호를 입력해주세요."
        ), 400

    try:

        with requests.Session() as session:

            login_url = (
                "https://www.wkbl.or.kr"
                "/member/login/login_v2_proc.asp"
            )

            payload = {
                "moveurl": "",
                "user_id": user_id,
                "user_pwd": user_pwd
            }

            # WKBL 로그인
            resp = session.post(
                login_url,
                data=payload,
                timeout=15
            )

            resp.raise_for_status()

            if "비밀번호가 일치하지 않습니다" in resp.text:

                return result(
                    False,
                    error="로그인 실패: 비밀번호를 확인해주세요."
                ), 401

            # 예약 페이지 요청
            ticket_url = (
                "https://www.wkbl.or.kr/ticket/ticketing.asp"
            )

            resp = session.get(
                ticket_url,
                timeout=15
            )

            resp.raise_for_status()

            soup = BeautifulSoup(
                resp.text,
                "html.parser"
            )

            el = soup.select_one(".btn_my_reserve")

            if not el:

                return result(
                    False,
                    error="예약 버튼을 찾지 못했습니다."
                ), 400

            raw_data = el.get("data-obj")

            if not raw_data:

                return result(
                    False,
                    error="예약 버튼에 계정 정보가 없습니다."
                ), 400

            obj = json.loads(raw_data)

            partner_no = obj.get("partnerNo")
            member_id_enc = obj.get("memberIdEnc")

            if not partner_no or not member_id_enc:

                return result(
                    False,
                    error="예약에 필요한 계정 정보가 없습니다."
                ), 400

            # 이중 URL 인코딩 방지
            params = {
                "partnerNo": unquote(partner_no),
                "memberIdEnc": unquote(member_id_enc)
            }

            base_url = (
                "https://facility.ticketlink.co.kr"
                "/facility/direct/member/reserve"
            )

            final_url = base_url + "?" + urlencode(params)

            return result(
                True,
                url=final_url
            )

    except requests.Timeout:

        return result(
            False,
            error="WKBL 서버 응답 시간이 초과되었습니다."
        ), 504

    except requests.RequestException as exc:

        app.logger.warning(
            "WKBL 요청 실패: %s",
            type(exc).__name__
        )

        return result(
            False,
            error="WKBL 서버 통신에 실패했습니다."
        ), 502

    except (ValueError, TypeError, KeyError):

        return result(
            False,
            error="WKBL 예약 정보를 해석하지 못했습니다."
        ), 500


if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        threaded=True
    )
