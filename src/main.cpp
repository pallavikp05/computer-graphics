// SkyFlight: a 2D OpenGL animation written in C++.
// FreeGLUT is used only for the window, keyboard/mouse events and frame timer.

#include <GL/freeglut.h>

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdlib>
#include <random>
#include <string>
#include <vector>

namespace {

constexpr int kWidth = 1100;
constexpr int kHeight = 680;
constexpr float kPi = 3.14159265358979323846f;

struct Color {
    float r, g, b, a = 1.0f;
};

struct Point {
    float x, y;
};

struct Cloud {
    float x, y, scale, speed;
};

struct Building {
    float x, width, height;
    int roof;
};

constexpr std::array<Building, 12> kBuildings{{
    {18, 56, 88, 0}, {82, 47, 120, 1}, {139, 74, 98, 2},
    {221, 61, 146, 0}, {291, 50, 104, 2}, {351, 88, 132, 0},
    {449, 58, 91, 1}, {517, 76, 154, 2}, {605, 62, 111, 0},
    {678, 91, 126, 2}, {779, 53, 83, 0}, {842, 70, 117, 1},
}};

std::vector<Cloud> gClouds{
    {60, 98, 0.82f, 15}, {350, 170, 1.12f, 21}, {720, 82, 0.72f, 13},
    {900, 240, 1.0f, 18}, {540, 300, 0.58f, 11},
};
std::vector<Point> gStars;
std::mt19937 gRandom{18};
std::uniform_real_distribution<float> gCloudY{70.0f, 300.0f};

float gPlaneX = -130.0f;
float gElapsed = 0.0f;
float gPropellerAngle = 0.0f;
float gSpeed = 1.0f;
float gWindowScale = 1.0f;
int gWindowWidth = kWidth;
int gWindowHeight = kHeight;
int gViewportX = 0;
int gViewportY = 0;
int gViewportWidth = kWidth;
int gViewportHeight = kHeight;
bool gPaused = false;
bool gNight = false;
bool gFullscreen = false;

Color rgb(int r, int g, int b, int a = 255) {
    return {r / 255.0f, g / 255.0f, b / 255.0f, a / 255.0f};
}

void setColor(Color color) {
    glColor4f(color.r, color.g, color.b, color.a);
}

void rectangle(float x, float y, float width, float height, Color color) {
    setColor(color);
    glBegin(GL_QUADS);
    glVertex2f(x, y);
    glVertex2f(x + width, y);
    glVertex2f(x + width, y + height);
    glVertex2f(x, y + height);
    glEnd();
}

void polygon(const std::vector<Point>& points, Color color) {
    setColor(color);
    glBegin(GL_POLYGON);
    for (const Point& point : points) glVertex2f(point.x, point.y);
    glEnd();
}

void circle(float cx, float cy, float radius, Color color, int segments = 32) {
    setColor(color);
    glBegin(GL_TRIANGLE_FAN);
    glVertex2f(cx, cy);
    for (int i = 0; i <= segments; ++i) {
        const float angle = 2.0f * kPi * static_cast<float>(i) / segments;
        glVertex2f(cx + std::cos(angle) * radius, cy + std::sin(angle) * radius);
    }
    glEnd();
}

void ellipse(float cx, float cy, float rx, float ry, Color color, int segments = 40) {
    setColor(color);
    glBegin(GL_TRIANGLE_FAN);
    glVertex2f(cx, cy);
    for (int i = 0; i <= segments; ++i) {
        const float angle = 2.0f * kPi * static_cast<float>(i) / segments;
        glVertex2f(cx + std::cos(angle) * rx, cy + std::sin(angle) * ry);
    }
    glEnd();
}

void line(float x1, float y1, float x2, float y2, Color color, float width = 2.0f) {
    setColor(color);
    glLineWidth(width);
    glBegin(GL_LINES);
    glVertex2f(x1, y1);
    glVertex2f(x2, y2);
    glEnd();
}

void roundedRectangle(float x, float y, float width, float height, float radius,
                      Color color, bool outline = false) {
    radius = std::min(radius, std::min(width, height) / 2.0f);
    constexpr int arcSteps = 8;
    const std::array<Point, 4> centers{{
        {x + width - radius, y + radius},
        {x + width - radius, y + height - radius},
        {x + radius, y + height - radius},
        {x + radius, y + radius},
    }};
    const std::array<float, 4> starts{{-kPi / 2, 0, kPi / 2, kPi}};
    setColor(color);
    glBegin(outline ? GL_LINE_LOOP : GL_POLYGON);
    for (int corner = 0; corner < 4; ++corner) {
        for (int step = 0; step <= arcSteps; ++step) {
            const float angle = starts[corner] + (kPi / 2.0f) * step / arcSteps;
            glVertex2f(centers[corner].x + std::cos(angle) * radius,
                       centers[corner].y + std::sin(angle) * radius);
        }
    }
    glEnd();
}

void text(float x, float y, const std::string& value, Color color,
          void* font = GLUT_BITMAP_HELVETICA_12) {
    setColor(color);
    glRasterPos2f(x, y);
    for (unsigned char character : value) glutBitmapCharacter(font, character);
}

Color skyTop() { return gNight ? rgb(7, 17, 48) : rgb(18, 105, 184); }
Color skyBottom() { return gNight ? rgb(59, 67, 112) : rgb(139, 211, 239); }

void drawSky() {
    const Color top = skyTop();
    const Color bottom = skyBottom();
    glBegin(GL_QUADS);
    glColor3f(top.r, top.g, top.b);
    glVertex2f(0, 0);
    glVertex2f(kWidth, 0);
    glColor3f(bottom.r, bottom.g, bottom.b);
    glVertex2f(kWidth, kHeight);
    glVertex2f(0, kHeight);
    glEnd();

    if (gNight) {
        for (const Point& star : gStars) circle(star.x, star.y, 1.7f, rgb(226, 237, 255));
    }

    const Color glow = gNight ? rgb(192, 207, 255, 28) : rgb(255, 227, 145, 30);
    circle(720, 180, 88, rgb(glow.r * 255, glow.g * 255, glow.b * 255, 12));
    circle(720, 180, 58, rgb(glow.r * 255, glow.g * 255, glow.b * 255, 18));
    if (gNight) {
        circle(720, 180, 25, rgb(228, 235, 255));
        circle(731, 169, 23, skyTop());
    } else {
        circle(720, 180, 30, rgb(255, 238, 174));
        circle(711, 171, 7, rgb(255, 247, 213));
    }
}

void drawCloud(const Cloud& cloud) {
    const float s = cloud.scale;
    const Color color = gNight ? rgb(205, 218, 246, 220) : rgb(255, 255, 255, 225);
    ellipse(cloud.x + 65 * s, cloud.y + 50 * s, 58 * s, 14 * s, color);
    circle(cloud.x + 42 * s, cloud.y + 39 * s, 23 * s, color);
    circle(cloud.x + 72 * s, cloud.y + 27 * s, 31 * s, color);
    circle(cloud.x + 105 * s, cloud.y + 41 * s, 22 * s, color);
}

void drawMountains() {
    const float offset = std::fmod(gElapsed * 9.0f * gSpeed, 560.0f);
    const Color distantMountain = gNight ? rgb(48, 68, 105) : rgb(119, 169, 190);
    const Color snow = gNight ? rgb(74, 96, 132) : rgb(225, 239, 233);
    for (int tile = -1; tile <= 3; ++tile) {
        const float x = tile * 560.0f - offset;
        polygon({{x - 80, 500}, {x + 96, 358}, {x + 218, 452},
                 {x + 351, 314}, {x + 535, 500}}, distantMountain);
        polygon({{x + 22, 500}, {x + 96, 358}, {x + 168, 447},
                 {x + 119, 416}, {x + 96, 390}, {x + 75, 418}}, snow);
    }
}

void drawHillsAndGround() {
    const float offset = std::fmod(gElapsed * 21.0f * gSpeed, 700.0f);
    const Color hillFar = gNight ? rgb(35, 80, 87) : rgb(78, 143, 133);
    const Color hillNear = gNight ? rgb(37, 99, 82) : rgb(99, 166, 132);
    for (int tile = -1; tile <= 2; ++tile) {
        const float x = tile * 700.0f - offset;
        polygon({{x - 120, 526}, {x + 118, 414}, {x + 318, 526}}, hillFar);
        polygon({{x + 220, 526}, {x + 457, 448}, {x + 700, 526}}, hillNear);
    }

    const int groundY = 520;
    rectangle(0, groundY, kWidth, kHeight - groundY,
              gNight ? rgb(25, 68, 59) : rgb(57, 126, 91));
    rectangle(0, groundY, kWidth, 7,
              gNight ? rgb(43, 96, 76) : rgb(103, 165, 111));

    const float treeOffset = std::fmod(gElapsed * 30.0f * gSpeed, 88.0f);
    const Color trunk = gNight ? rgb(48, 61, 56) : rgb(91, 83, 61);
    const std::array<Color, 3> leaves = gNight
        ? std::array<Color, 3>{rgb(34, 69, 70), rgb(41, 83, 77), rgb(48, 91, 82)}
        : std::array<Color, 3>{rgb(39, 102, 82), rgb(48, 121, 88), rgb(65, 136, 93)};
    int index = 0;
    for (int baseX = -90; baseX < kWidth + 110; baseX += 88, ++index) {
        const float x = baseX - treeOffset;
        if (x < 410) continue;
        const float height = 20.0f + (index * 17 % 17);
        rectangle(x - 2, groundY - height + 13, 5, height - 10, trunk);
        circle(x, groundY - height + 7, 11 + height / 5, leaves[index % leaves.size()]);
    }

    const Color grass = gNight ? rgb(42, 91, 70) : rgb(76, 145, 93);
    const float grassOffset = std::fmod(gElapsed * 105.0f * gSpeed, 90.0f);
    for (int x = -100; x < kWidth + 100; x += 90) {
        const float xx = x - grassOffset;
        line(xx, groundY + 8, xx - 32, 568, grass, 2.0f);
        line(xx + 18, groundY + 13, xx + 49, 561, grass, 2.0f);
    }
}

void drawCityLayer(float offset, bool foreground) {
    const float baseline = foreground ? 520.0f : 470.0f;
    const std::array<Color, 4> dayFar{{rgb(81, 128, 151), rgb(93, 143, 163), rgb(73, 120, 146), rgb(102, 150, 169)}};
    const std::array<Color, 4> dayNear{{rgb(35, 78, 111), rgb(42, 91, 124), rgb(49, 99, 131), rgb(32, 70, 103)}};
    const std::array<Color, 4> nightFar{{rgb(42, 62, 91), rgb(49, 72, 100), rgb(38, 57, 84), rgb(55, 76, 101)}};
    const std::array<Color, 4> nightNear{{rgb(24, 42, 72), rgb(29, 52, 84), rgb(35, 59, 91), rgb(21, 37, 67)}};
    const auto& colors = gNight ? (foreground ? nightNear : nightFar)
                                : (foreground ? dayNear : dayFar);

    for (int tile : {-1100, 0, 1100, 2200}) {
        for (std::size_t i = 0; i < kBuildings.size(); ++i) {
            const Building& building = kBuildings[i];
            const float width = foreground ? building.width : std::max(36.0f, building.width - 10.0f);
            const float height = foreground ? building.height * 0.72f : building.height * 0.38f;
            const float x = tile + building.x - offset;
            const float top = baseline - height;
            const Color body = colors[i % colors.size()];
            const Color shade{std::max(0.0f, body.r - 0.07f),
                              std::max(0.0f, body.g - 0.07f),
                              std::max(0.0f, body.b - 0.07f), 1.0f};
            rectangle(x, top, width, height, body);
            polygon({{x + width - 9, top + 5}, {x + width, top},
                     {x + width, baseline}, {x + width - 9, baseline}}, shade);
            line(x + 3, top + 3, x + width - 11, top + 3,
                 {std::min(1.0f, body.r + 0.09f), std::min(1.0f, body.g + 0.09f),
                  std::min(1.0f, body.b + 0.09f), 1.0f}, 1.5f);

            if (building.roof == 2) rectangle(x + width / 4, top - 7, width / 2, 7, shade);
            if (building.roof == 1) {
                line(x + width / 2, top, x + width / 2, top - 17, shade, 2.0f);
                circle(x + width / 2, top - 18, 2.2f,
                       gNight ? rgb(255, 201, 113) : rgb(207, 232, 241));
            }

            const Color windowColor = gNight ? rgb(250, 202, 119) : rgb(157, 207, 220);
            int row = 0;
            for (float wy = top + 13; wy < baseline - 8; wy += 17, ++row) {
                int column = 0;
                for (float wx = x + 8; wx < x + width - 10; wx += 13, ++column) {
                    const bool lit = (static_cast<int>(i) * 3 + row * 2 + column) % 5 != 0;
                    if (!gNight || lit) rectangle(wx, wy, 5, 7, windowColor);
                }
            }
        }
    }
}

void drawBackground() {
    drawSky();
    for (const Cloud& cloud : gClouds) drawCloud(cloud);
    drawCityLayer(std::fmod(gElapsed * 13.0f * gSpeed, 1100.0f), false);
    drawMountains();
    drawHillsAndGround();
    drawCityLayer(std::fmod(gElapsed * 27.0f * gSpeed, 1100.0f), true);
}

void drawAirplane() {
    glPushMatrix();
    const float y = 270.0f + std::sin(gElapsed * 2.0f) * 12.0f;
    glTranslatef(gPlaneX, y, 0.0f);
    glRotatef(std::sin(gElapsed * 1.4f) * 2.2f, 0, 0, 1);

    // Tail surfaces, wings, fuselage and engine nacelle.
    polygon({{-98, 0}, {-145, -35}, {-93, -13}, {-70, -3}}, rgb(200, 58, 63));
    polygon({{-90, -4}, {-121, -48}, {-77, -21}, {-58, -5}}, rgb(189, 44, 55));
    polygon({{-29, -8}, {-83, -73}, {-49, -68}, {18, -12}, {39, -3}}, rgb(27, 91, 155));
    polygon({{-22, 8}, {-76, 72}, {-42, 66}, {22, 13}, {42, 2}}, rgb(20, 72, 130));
    ellipse(-3, 47, 29, 8, rgb(196, 211, 219));
    ellipse(-3, 50, 30, 4, rgb(112, 137, 151));

    polygon({{-146, -3}, {-98, -15}, {-14, -17}, {84, -14},
             {132, -7}, {151, 0}, {132, 8}, {84, 14}, {-18, 12}, {-105, 8}}, rgb(244, 248, 246));
    polygon({{-105, 7}, {-18, 10}, {84, 9}, {136, 3}, {126, 10}, {80, 17}, {-24, 16}}, rgb(210, 224, 234));
    polygon({{-88, 3}, {49, 3}, {123, -2}, {113, 4}, {45, 9}, {-87, 9}}, rgb(217, 60, 61));
    polygon({{76, -13}, {99, -11}, {123, -5}, {78, -5}}, rgb(30, 99, 145));
    for (float x : {-5.0f, 14.0f, 33.0f, 52.0f}) ellipse(x, -7, 5, 3.5f, rgb(80, 154, 190));

    glPushMatrix();
    glTranslatef(153, 0, 0);
    glRotatef(gPropellerAngle, 0, 0, 1);
    line(0, -27, 0, 27, rgb(36, 50, 67), 4.0f);
    glPopMatrix();
    circle(153, 0, 6, rgb(220, 68, 57));
    glPopMatrix();
}

void button(float x, float y, float width, const std::string& label, bool active = false) {
    roundedRectangle(x, y, width, 38, 18,
                     active ? rgb(31, 75, 103) : rgb(29, 58, 82));
    roundedRectangle(x, y, width, 38, 18, rgb(111, 173, 205), true);
    const float approximateTextWidth = static_cast<float>(label.size()) * 7.0f;
    text(x + (width - approximateTextWidth) / 2.0f, y + 24, label,
         rgb(255, 255, 255), GLUT_BITMAP_HELVETICA_12);
}

void drawHud() {
    roundedRectangle(24, 22, 286, 77, 18, rgb(12, 37, 62));
    roundedRectangle(24, 22, 4, 77, 2, rgb(84, 170, 211));
    text(44, 55, "SKYFLIGHT", rgb(245, 250, 255), GLUT_BITMAP_HELVETICA_18);
    text(46, 78, "2D OPENGL ANIMATION  /  FLIGHT 01", rgb(157, 202, 224));
    circle(44, 127, 5, gPaused ? rgb(250, 185, 75) : rgb(107, 225, 168));
    const std::string status = gPaused ? "PAUSED" : "IN FLIGHT";
    text(57, 131, status + "   |   SPEED " + std::to_string(gSpeed).substr(0, 3) + "x",
         rgb(236, 248, 252));

    roundedRectangle(kWidth / 2.0f - 330, kHeight - 76, 660, 54, 18, rgb(12, 37, 62));
    button(kWidth / 2.0f - 305, kHeight - 68, 120, gPaused ? "Resume" : "Pause", gPaused);
    button(kWidth / 2.0f - 168, kHeight - 68, 58, "-");
    button(kWidth / 2.0f - 95, kHeight - 68, 58, "+");
    button(kWidth / 2.0f + 5, kHeight - 68, 120, "Reset");
    button(kWidth / 2.0f + 155, kHeight - 68, 135, gNight ? "Day" : "Night", gNight);
    text(357, kHeight - 96,
         "SPACE pause  |  UP/DOWN speed  |  N day/night  |  R reset  |  F11 fullscreen  |  ESC quit",
         rgb(18, 58, 79));
}

void display() {
    glViewport(gViewportX, gViewportY, gViewportWidth, gViewportHeight);
    glMatrixMode(GL_PROJECTION);
    glLoadIdentity();
    glOrtho(0, kWidth, kHeight, 0, -1, 1);
    glMatrixMode(GL_MODELVIEW);
    glLoadIdentity();
    glEnable(GL_BLEND);
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA);
    glEnable(GL_LINE_SMOOTH);
    glClearColor(0.05f, 0.12f, 0.18f, 1.0f);
    glClear(GL_COLOR_BUFFER_BIT);
    drawBackground();
    drawAirplane();
    drawHud();
    glutSwapBuffers();
}

void reshape(int width, int height) {
    gWindowWidth = std::max(width, 1);
    gWindowHeight = std::max(height, 1);
    gWindowScale = std::min(static_cast<float>(gWindowWidth) / kWidth,
                            static_cast<float>(gWindowHeight) / kHeight);
    gViewportWidth = static_cast<int>(kWidth * gWindowScale);
    gViewportHeight = static_cast<int>(kHeight * gWindowScale);
    gViewportX = (gWindowWidth - gViewportWidth) / 2;
    gViewportY = (gWindowHeight - gViewportHeight) / 2;
    glutPostRedisplay();
}

void resetFlight() {
    gElapsed = 0.0f;
    gPlaneX = -130.0f;
    gPropellerAngle = 0.0f;
    gSpeed = 1.0f;
    gPaused = false;
}

void keyboard(unsigned char key, int, int) {
    switch (key) {
        case 27: std::exit(0); // Esc
        case ' ': gPaused = !gPaused; break;
        case '+': case '=': gSpeed = std::min(3.0f, gSpeed + 0.2f); break;
        case '-': case '_': gSpeed = std::max(0.2f, gSpeed - 0.2f); break;
        case 'n': case 'N': gNight = !gNight; break;
        case 'r': case 'R': resetFlight(); break;
        default: break;
    }
    glutPostRedisplay();
}

void specialKey(int key, int, int) {
    if (key == GLUT_KEY_UP) gSpeed = std::min(3.0f, gSpeed + 0.2f);
    else if (key == GLUT_KEY_DOWN) gSpeed = std::max(0.2f, gSpeed - 0.2f);
    else if (key == GLUT_KEY_F11) {
        if (gFullscreen) glutLeaveFullScreen();
        else glutFullScreen();
        gFullscreen = !gFullscreen;
    }
    glutPostRedisplay();
}

void mouse(int buttonId, int state, int x, int y) {
    if (buttonId != GLUT_LEFT_BUTTON || state != GLUT_DOWN) return;
    const float windowWidth = static_cast<float>(std::max(glutGet(GLUT_WINDOW_WIDTH), 1));
    const float windowHeight = static_cast<float>(std::max(glutGet(GLUT_WINDOW_HEIGHT), 1));
    const float scale = std::min(windowWidth / kWidth, windowHeight / kHeight);
    if (scale <= 0) return;
    const float viewportWidth = kWidth * scale;
    const float viewportHeight = kHeight * scale;
    const float leftMargin = (windowWidth - viewportWidth) / 2.0f;
    const float topMargin = (windowHeight - viewportHeight) / 2.0f;
    const float logicalX = (x - leftMargin) / scale;
    const float logicalY = (y - topMargin) / scale;
    const float center = kWidth / 2.0f;
    const float controlY = kHeight - 68.0f;
    const auto hit = [logicalX, logicalY](float left, float top, float width) {
        constexpr float paddingX = 12.0f;
        constexpr float paddingY = 18.0f;
        return logicalX >= left - paddingX && logicalX <= left + width + paddingX &&
               logicalY >= top - paddingY && logicalY <= top + 38.0f + paddingY;
    };
    if (hit(center - 305, controlY, 120)) gPaused = !gPaused;
    else if (hit(center - 168, controlY, 58)) gSpeed = std::max(0.2f, gSpeed - 0.2f);
    else if (hit(center - 95, controlY, 58)) gSpeed = std::min(3.0f, gSpeed + 0.2f);
    else if (hit(center + 5, controlY, 120)) resetFlight();
    else if (hit(center + 155, controlY, 135)) gNight = !gNight;
    glutPostRedisplay();
}

void update(int) {
    static int previousTick = glutGet(GLUT_ELAPSED_TIME);
    const int currentTick = glutGet(GLUT_ELAPSED_TIME);
    const float dt = std::min((currentTick - previousTick) / 1000.0f, 0.05f);
    previousTick = currentTick;

    if (!gPaused) {
        gElapsed += dt;
        gPlaneX += 150.0f * gSpeed * dt;
        if (gPlaneX > kWidth + 160) gPlaneX = -150;
        gPropellerAngle = std::fmod(gPropellerAngle + 1100.0f * dt * gSpeed, 360.0f);
        for (Cloud& cloud : gClouds) {
            cloud.x -= cloud.speed * gSpeed * dt;
            if (cloud.x < -150.0f * cloud.scale) {
                cloud.x = kWidth + 80.0f + static_cast<float>(gRandom() % 201);
                cloud.y = gCloudY(gRandom);
            }
        }
    }
    glutPostRedisplay();
    glutTimerFunc(16, update, 0);
}

} // namespace

int main(int argc, char** argv) {
    std::uniform_real_distribution<float> starX(25.0f, kWidth - 25.0f);
    std::uniform_real_distribution<float> starY(25.0f, 390.0f);
    for (int i = 0; i < 72; ++i) gStars.push_back({starX(gRandom), starY(gRandom)});

    glutInit(&argc, argv);
    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA);
    glutInitContextVersion(2, 1);
    glutInitWindowSize(kWidth, kHeight);
    glutInitWindowPosition(100, 80);
    glutCreateWindow("SkyFlight | OpenGL 2D Animation");
    glutDisplayFunc(display);
    glutReshapeFunc(reshape);
    glutKeyboardFunc(keyboard);
    glutSpecialFunc(specialKey);
    glutMouseFunc(mouse);
    glutTimerFunc(16, update, 0);
    glutMainLoop();
    return 0;
}
