// Glossy pastel glass objects in a soft studio, for Cross Cleanse's image cards.
// Perspective camera, ray-marched SDFs, real refraction with RGB dispersion, Fresnel reflections,
// a glossy floor with reflections and a soft contact shadow.
// usage: glass3d <torus|bottle|molecule> <width> <height> <out.rgb>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { float x, y, z; } v3;
static v3 V(float x, float y, float z) { v3 r = {x, y, z}; return r; }
static v3 add(v3 a, v3 b) { return V(a.x+b.x, a.y+b.y, a.z+b.z); }
static v3 sub(v3 a, v3 b) { return V(a.x-b.x, a.y-b.y, a.z-b.z); }
static v3 mul(v3 a, float s) { return V(a.x*s, a.y*s, a.z*s); }
static v3 mulv(v3 a, v3 b) { return V(a.x*b.x, a.y*b.y, a.z*b.z); }
static float dot(v3 a, v3 b) { return a.x*b.x + a.y*b.y + a.z*b.z; }
static float len(v3 a) { return sqrtf(dot(a, a)); }
static v3 nrm(v3 a) { float l = len(a); return l > 0 ? mul(a, 1.f/l) : a; }
static v3 mixv(v3 a, v3 b, float t) { return add(mul(a, 1-t), mul(b, t)); }
static v3 cross(v3 a, v3 b) { return V(a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x); }
static float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static float sstep(float a, float b, float x) { float t = clampf((x-a)/(b-a), 0, 1); return t*t*(3-2*t); }
static v3 hex(int h) { return V(((h>>16)&255)/255.f, ((h>>8)&255)/255.f, (h&255)/255.f); }
static v3 refl(v3 i, v3 n) { return sub(i, mul(n, 2*dot(i, n))); }
static int refr(v3 i, v3 n, float eta, v3 *o) {
  float c = dot(n, i), k = 1 - eta*eta*(1 - c*c);
  if (k < 0) return 0;
  *o = nrm(sub(mul(i, eta), mul(n, eta*c + sqrtf(k)))); return 1;
}

static int scene;
static const float FLOOR = -1.0f;

static v3 rotx(v3 p, float a) { float c = cosf(a), s = sinf(a); return V(p.x, c*p.y - s*p.z, s*p.y + c*p.z); }
static v3 roty(v3 p, float a) { float c = cosf(a), s = sinf(a); return V(c*p.x + s*p.z, p.y, -s*p.x + c*p.z); }
static v3 rotz(v3 p, float a) { float c = cosf(a), s = sinf(a); return V(c*p.x - s*p.y, s*p.x + c*p.y, p.z); }
static float smin(float a, float b, float k) { float h = clampf(.5f + .5f*(b - a)/k, 0, 1); return b*(1-h) + a*h - k*h*(1-h); }
static float sd_capsule(v3 p, v3 a, v3 b, float r) {
  v3 pa = sub(p, a), ba = sub(b, a); float h = clampf(dot(pa, ba)/dot(ba, ba), 0, 1);
  return len(sub(pa, mul(ba, h))) - r;
}
static float sd_rcyl(v3 p, float r, float h, float rr) {   // rounded cylinder, centred, half-height h
  float dx = sqrtf(p.x*p.x + p.z*p.z) - r + rr, dy = fabsf(p.y) - h + rr;
  float o = sqrtf(fmaxf(dx, 0)*fmaxf(dx, 0) + fmaxf(dy, 0)*fmaxf(dy, 0));
  return fminf(fmaxf(dx, dy), 0) + o - rr;
}

static float sdf(v3 p) {
  if (scene == 0) {                       // glass torus, tilted, floating just above the floor
    v3 q = rotz(rotx(sub(p, V(0, -.22f, 0)), 1.05f), .32f);
    float a = sqrtf(q.x*q.x + q.z*q.z) - .62f;
    return sqrtf(a*a + q.y*q.y) - .26f;
  } else if (scene == 1) {                // glass dropper bottle
    v3 q = roty(sub(p, V(0, 0, 0)), .4f);
    float body = sd_rcyl(sub(q, V(0, -.55f, 0)), .5f, .45f, .2f);
    float shoulder = sd_rcyl(sub(q, V(0, -.05f, 0)), .3f, .1f, .1f);
    float neck = sd_rcyl(sub(q, V(0, .14f, 0)), .17f, .14f, .05f);
    float collar = sd_rcyl(sub(q, V(0, .34f, 0)), .2f, .08f, .04f);
    float bulb = sd_capsule(q, V(0, .44f, 0), V(0, .72f, 0), .15f);
    float d = smin(body, shoulder, .12f); d = smin(d, neck, .06f);
    d = fminf(d, collar); d = smin(d, bulb, .03f);
    return d;
  } else {                                // glass molecule: spheres joined by rods
    v3 q = roty(sub(p, V(0, -.25f, 0)), .5f);
    v3 c[4] = { V(0, 0, 0), V(-.72f, .34f, .1f), V(.66f, .42f, -.2f), V(.12f, -.36f, .55f) };
    float rr[4] = { .40f, .26f, .30f, .22f };
    float d = 1e9f;
    for (int i = 0; i < 4; i++) d = fminf(d, len(sub(q, c[i])) - rr[i]);
    for (int i = 1; i < 4; i++) d = smin(d, sd_capsule(q, c[0], c[i], .075f), .06f);
    return d;
  }
}
static v3 normal(v3 p) {
  float e = 6e-4f;
  return nrm(V(sdf(add(p, V(e,0,0))) - sdf(sub(p, V(e,0,0))),
               sdf(add(p, V(0,e,0))) - sdf(sub(p, V(0,e,0))),
               sdf(add(p, V(0,0,e))) - sdf(sub(p, V(0,0,e)))));
}
static float march(v3 ro, v3 rd, float tmax) {
  float t = 0;
  for (int i = 0; i < 220; i++) { float d = sdf(add(ro, mul(rd, t))); if (d < 2e-4f) return t; t += d; if (t > tmax) break; }
  return -1;
}
static float march_inside(v3 ro, v3 rd) {     // distance to the far side of the glass
  float t = 0.002f;
  for (int i = 0; i < 160; i++) { float d = -sdf(add(ro, mul(rd, t))); if (d < 2e-4f) return t; t += fmaxf(d, 1e-3f); if (t > 6) break; }
  return t;
}

// Studio: warm peach on the left, pink in the middle, cool lilac-blue on the right,
// two big soft boxes that become the glossy highlights.
static v3 env(v3 d) {
  float h = clampf(d.x*.9f + .5f, 0, 1);
  v3 c = h < .5f ? mixv(hex(0xFBD6C2), hex(0xF6D3DE), h*2) : mixv(hex(0xF6D3DE), hex(0xD6DAF5), (h-.5f)*2);
  c = mixv(c, hex(0xFFF7F2), sstep(-.1f, .8f, d.y)*.55f);           // brighter towards the top
  c = mixv(c, hex(0xF3E6EE), sstep(.0f, -.6f, d.y)*.4f);
  c = mixv(c, d.x < 0 ? hex(0xE9A98F) : hex(0x9DAEE6), sstep(.35f, 1.f, fabsf(d.x))*.55f);   // peach wall left, blue wall right
  c = mixv(c, hex(0xC8B4D8), sstep(.15f, -.25f, d.y)*sstep(-.9f, -.3f, d.y)*.35f);          // soft lilac band at horizon
  // soft boxes: a large warm-white one up-left, a cool one on the right
  float b1 = sstep(.82f, .93f, dot(d, nrm(V(-.6f, .55f, -.58f))));
  float b2 = sstep(.84f, .95f, dot(d, nrm(V(.8f, .25f, -.55f))));
  float b3 = sstep(.90f, .97f, dot(d, nrm(V(.1f, .95f, .2f))));      // overhead strip
  c = add(c, mul(hex(0xFFFBF6), b1*1.1f));
  c = add(c, mul(hex(0xB5D2FF), b2*1.1f));
  float b4 = sstep(.86f, .95f, dot(d, nrm(V(-.8f, -.05f, -.6f))));
  c = add(c, mul(hex(0xFFC9DC), b4*.8f));                          // pink bounce card behind-left
  c = add(c, mul(hex(0xFFF1F4), b3*.6f));
  return c;
}
// thin-film tint for reflections: pink, peach, blue
static v3 film(float ph) {
  v3 k[4] = { hex(0xFFD2E4), hex(0xFFE2CC), hex(0xCFE2FF), hex(0xE6D6FF) };
  float f = ph - floorf(ph); f *= 4; int i = (int)f; float t = f - i;
  return mixv(k[i % 4], k[(i + 1) % 4], t*t*(3 - 2*t));
}

static float soft_shadow(v3 p, v3 l) {
  float res = 1, t = .02f;
  for (int i = 0; i < 64; i++) { float h = sdf(add(p, mul(l, t))); res = fminf(res, 10*h/t); t += clampf(h, .01f, .2f); if (res < .001f || t > 4) break; }
  return clampf(res, 0, 1);
}

static v3 floor_color(v3 p, v3 rd, int bounce);
static v3 shade_glass(v3 p, v3 rd, int bounce);

// what a ray sees after it leaves the glass (no further glass, to keep it fast)
static v3 trace_out(v3 ro, v3 rd, int bounce) {
  if (bounce > 0) {
    float t = march(ro, rd, 8);
    if (t > 0) return shade_glass(add(ro, mul(rd, t)), rd, bounce - 1);
  }
  if (rd.y < -1e-3f) {
    float tf = (FLOOR - ro.y)/rd.y;
    if (tf > 0) return floor_color(add(ro, mul(rd, tf)), rd, 0);
  }
  return env(rd);
}

static v3 floor_color(v3 p, v3 rd, int bounce) {
  // pastel floor that fades into the backdrop with distance
  float far = sstep(1.5f, 7.f, len(V(p.x, 0, p.z)));
  v3 base = mixv(env(V(rd.x, .15f, rd.z)), hex(0xF8EEF0), .35f);
  base = mixv(base, env(V(rd.x, .05f, 1)), far);
  // soft contact shadow, tinted lilac rather than grey
  float sh = soft_shadow(add(p, V(0, .001f, 0)), nrm(V(-.25f, 1, -.15f)));
  float ao = sstep(0.f, .9f, sdf(p));
  float shade = .55f + .45f*fminf(sh, ao*1.1f);
  base = mixv(mulv(base, hex(0xD9CFE6)), base, shade);
  // glossy reflection of the object
  if (bounce >= 0) {
    v3 r = refl(rd, V(0, 1, 0));
    float t = march(add(p, V(0, .002f, 0)), r, 6);
    float fres = .12f + .5f*powf(1 - fabsf(rd.y), 5);
    if (t > 0) {
      v3 c = shade_glass(add(add(p, V(0, .002f, 0)), mul(r, t)), r, 0);
      base = mixv(base, c, fres*(1 - sstep(0.f, 1.6f, t))*1.6f*(1 - far));
    }
  }
  return base;
}

static v3 shade_glass(v3 p, v3 rd, int bounce) {
  v3 n = normal(p);
  float c = clampf(-dot(rd, n), 0, 1);
  float fres = .08f + .92f*powf(1 - c, 3.f);
  v3 R = refl(rd, n);
  v3 rc = env(R);
  rc = mulv(rc, mixv(V(1,1,1), film(1.6f*(1 - c) + .3f*p.y + .2f*p.x), .55f));
  // refraction with dispersion: a slightly different bend per colour channel
  float etas[3] = { 1.44f, 1.47f, 1.51f };
  v3 col = V(0, 0, 0);
  for (int k = 0; k < 3; k++) {
    v3 t1;
    if (!refr(rd, n, 1.f/etas[k], &t1)) t1 = R;
    v3 pin = sub(p, mul(n, 3e-3f));
    float L = march_inside(pin, t1);
    v3 pe = add(pin, mul(t1, L));
    v3 ne = mul(normal(pe), -1.f);
    v3 t2;
    if (!refr(t1, ne, etas[k], &t2)) t2 = refl(t1, ne);
    v3 seen = trace_out(sub(pe, mul(ne, 3e-3f)), t2, bounce);
    // a gentle pink-peach body colour that deepens with thickness
    v3 tint = V(expf(-L*.03f), expf(-L*.10f), expf(-L*.07f));
    seen = mulv(seen, tint);
    if (k == 0) col.x = seen.x; else if (k == 1) col.y = seen.y; else col.z = seen.z;
  }
  v3 out = mixv(col, rc, fres);
  // crisp highlights from the key light
  v3 h = nrm(sub(nrm(V(-.6f, .55f, -.58f)), rd));
  float sp = powf(clampf(dot(n, h), 0, 1), 280.f)*1.4f;
  out = add(out, V(sp, sp, sp));
  return out;
}

int main(int argc, char **argv) {
  if (argc < 5) return 1;
  scene = !strcmp(argv[1], "torus") ? 0 : !strcmp(argv[1], "bottle") ? 1 : 2;
  int W = atoi(argv[2]), H = atoi(argv[3]), SS = W > 1000 ? 3 : 2;
  v3 eye = V(0, .42f, -3.2f), at = V(0, -.30f, 0);
  v3 fw = nrm(sub(at, eye)), rt = nrm(cross(V(0,1,0), fw)), up = cross(fw, rt);
  float fov = tanf(24.f * 3.14159f/180.f);
  unsigned char *img = malloc((size_t)W*H*3);
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
    v3 acc = V(0, 0, 0);
    for (int sy = 0; sy < SS; sy++) for (int sx = 0; sx < SS; sx++) {
      float u = ((x + (sx+.5f)/SS)/W*2 - 1) * fov * W/H;
      float v = -((y + (sy+.5f)/SS)/H*2 - 1) * fov;
      v3 rd = nrm(add(fw, add(mul(rt, u), mul(up, v))));
      float t = march(eye, rd, 12);
      float tf = rd.y < 0 ? (FLOOR - eye.y)/rd.y : 1e9f;
      v3 c;
      if (t > 0 && t < tf) c = shade_glass(add(eye, mul(rd, t)), rd, 1);
      else if (tf < 1e8f) c = floor_color(add(eye, mul(rd, tf)), rd, 0);
      else c = env(rd);
      acc = add(acc, c);
    }
    acc = mul(acc, 1.f/(SS*SS));
    // soft filmic roll-off so highlights glow instead of clipping
    float k[3] = { acc.x, acc.y, acc.z };
    for (int i = 0; i < 3; i++) { float q = k[i]; q = q < .82f ? q : .82f + (1 - .82f)*(1 - expf(-(q - .82f)/(1 - .82f))); k[i] = q; }
    unsigned char *o = img + ((size_t)y*W + x)*3;
    for (int i = 0; i < 3; i++) o[i] = (unsigned char)(clampf(k[i], 0, 1)*255 + .5f);
  }
  FILE *f = fopen(argv[4], "wb"); fwrite(img, 1, (size_t)W*H*3, f); fclose(f);
  return 0;
}
