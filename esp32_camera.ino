
#include "esp_camera.h"
#include <WiFi.h>
#include "esp_http_server.h"

// Wi-Fi credentials
const char* WIFI_SSID = "YOUR_WIFI_NAME";
const char* WIFI_PASSWORD = "YOUR_WIFI_PASSWORD";

// AI-Thinker ESP32-CAM pin configuration
#define PWDN_GPIO_NUM   32
#define RESET_GPIO_NUM  -1
#define XCLK_GPIO_NUM    0
#define SIOD_GPIO_NUM   26
#define SIOC_GPIO_NUM   27
#define Y9_GPIO_NUM     35
#define Y8_GPIO_NUM     34
#define Y7_GPIO_NUM     39
#define Y6_GPIO_NUM     36
#define Y5_GPIO_NUM     21
#define Y4_GPIO_NUM     19
#define Y3_GPIO_NUM     18
#define Y2_GPIO_NUM      5
#define VSYNC_GPIO_NUM  25
#define HREF_GPIO_NUM   23
#define PCLK_GPIO_NUM   22
#define FLASH_LED_PIN    4

httpd_handle_t server = NULL;
httpd_handle_t stream_server = NULL;

// Capture a fresh photograph
static esp_err_t capture_handler(httpd_req_t *req) {
  camera_fb_t *fb = esp_camera_fb_get();

  if (fb) {
    esp_camera_fb_return(fb);
  }

  fb = esp_camera_fb_get();

  if (!fb) {
    httpd_resp_send_500(req);
    return ESP_FAIL;
  }

  httpd_resp_set_type(req, "image/jpeg");
  httpd_resp_set_hdr(req, "Access-Control-Allow-Origin", "*");

  esp_err_t res = httpd_resp_send(
    req,
    (const char *)fb->buf,
    fb->len
  );

  esp_camera_fb_return(fb);
  return res;
}

// MJPEG live video configuration
#define PART_BOUNDARY "123456789000000000000987654321"

static const char *STREAM_CONTENT_TYPE =
  "multipart/x-mixed-replace;boundary=" PART_BOUNDARY;

static const char *STREAM_BOUNDARY =
  "\r\n--" PART_BOUNDARY "\r\n";

static const char *STREAM_PART =
  "Content-Type: image/jpeg\r\nContent-Length: %u\r\n\r\n";

// Stream live camera frames
static esp_err_t stream_handler(httpd_req_t *req) {
  esp_err_t res = httpd_resp_set_type(
    req,
    STREAM_CONTENT_TYPE
  );

  if (res != ESP_OK) return res;

  httpd_resp_set_hdr(
    req,
    "Access-Control-Allow-Origin",
    "*"
  );

  char part[64];

  while (true) {
    camera_fb_t *fb = esp_camera_fb_get();

    if (!fb) {
      res = ESP_FAIL;
      break;
    }

    res = httpd_resp_send_chunk(
      req,
      STREAM_BOUNDARY,
      strlen(STREAM_BOUNDARY)
    );

    if (res == ESP_OK) {
      size_t hlen = snprintf(
        part,
        sizeof(part),
        STREAM_PART,
        fb->len
      );

      res = httpd_resp_send_chunk(req, part, hlen);
    }

    if (res == ESP_OK) {
      res = httpd_resp_send_chunk(
        req,
        (const char *)fb->buf,
        fb->len
      );
    }

    esp_camera_fb_return(fb);

    if (res != ESP_OK) break;
  }

  return res;
}

// Start HTTP servers
void startServer() {

  // Photograph server: port 80
  httpd_config_t config = HTTPD_DEFAULT_CONFIG();

  httpd_uri_t capture_uri = {
    "/capture",
    HTTP_GET,
    capture_handler,
    NULL
  };

  if (httpd_start(&server, &config) == ESP_OK) {
    httpd_register_uri_handler(server, &capture_uri);
  }

  // Live video server: port 81
  config.server_port = 81;
  config.ctrl_port += 1;

  httpd_uri_t stream_uri = {
    "/stream",
    HTTP_GET,
    stream_handler,
    NULL
  };

  if (httpd_start(&stream_server, &config) == ESP_OK) {
    httpd_register_uri_handler(stream_server, &stream_uri);
  }
}

void setup() {
  Serial.begin(115200);

  pinMode(FLASH_LED_PIN, OUTPUT);
  digitalWrite(FLASH_LED_PIN, LOW);

  // Configure camera
  camera_config_t c = {};

  c.ledc_channel = LEDC_CHANNEL_0;
  c.ledc_timer = LEDC_TIMER_0;

  c.pin_d0 = Y2_GPIO_NUM;
  c.pin_d1 = Y3_GPIO_NUM;
  c.pin_d2 = Y4_GPIO_NUM;
  c.pin_d3 = Y5_GPIO_NUM;
  c.pin_d4 = Y6_GPIO_NUM;
  c.pin_d5 = Y7_GPIO_NUM;
  c.pin_d6 = Y8_GPIO_NUM;
  c.pin_d7 = Y9_GPIO_NUM;

  c.pin_xclk = XCLK_GPIO_NUM;
  c.pin_pclk = PCLK_GPIO_NUM;
  c.pin_vsync = VSYNC_GPIO_NUM;
  c.pin_href = HREF_GPIO_NUM;

  c.pin_sccb_sda = SIOD_GPIO_NUM;
  c.pin_sccb_scl = SIOC_GPIO_NUM;

  c.pin_pwdn = PWDN_GPIO_NUM;
  c.pin_reset = RESET_GPIO_NUM;

  c.xclk_freq_hz = 20000000;
  c.pixel_format = PIXFORMAT_JPEG;

  c.frame_size = FRAMESIZE_SVGA;
  c.jpeg_quality = 8;
  c.fb_count = 2;
  c.grab_mode = CAMERA_GRAB_LATEST;

  Serial.println("Starting camera...");

  if (esp_camera_init(&c) != ESP_OK) {
    Serial.println("Camera initialization failed.");
    Serial.println("Check camera ribbon cable and power.");
    return;
  }

  // Configure camera colour settings
  sensor_t *s = esp_camera_sensor_get();

  s->set_whitebal(s, 0);
  s->set_awb_gain(s, 0);
  s->set_wb_mode(s, 0);

  s->set_exposure_ctrl(s, 1);
  s->set_gain_ctrl(s, 1);

  s->set_brightness(s, 0);
  s->set_saturation(s, 1);

  // Connect to Wi-Fi
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);

  Serial.print("Connecting to Wi-Fi");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.println("Wi-Fi connected!");

  // Start camera servers
  startServer();

  Serial.print("Photo URL: http://");
  Serial.print(WiFi.localIP());
  Serial.println("/capture");

  Serial.print("Video URL: http://");
  Serial.print(WiFi.localIP());
  Serial.println(":81/stream");
}

void loop() {
  delay(10000);
}
