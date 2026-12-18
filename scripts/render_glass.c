// Clear, iridescent glass objects for Cross Cleanse (orthographic, ray-marched).
// usage: glass <blob|bubble|lens> <width> <height> <out.rgba>
// Output is straight-alpha RGBA: the centre of each object is mostly see-through,
// the rim is bright, with thin-film colour and a warm caustic glow inside.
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
static float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static float smoothf(float a, float b, float x) { float t = clampf((x-a)/(b-a), 0, 1); return t*t*(3-2*t); }
static v3 hex(int h) { return V(((h>>16)&255)/255.f, ((h>>8)&255)/255.f, (h&255)/255.f); }
static int scene;

static float sd_ellipsoid(v3 p, v3 r) {
  float k0 = len(V(p.x/r.x, p.y/r.y, p.z/r.z));
  float k1 = len(V(p.x/(r.x*r.x), p.y/(r.y*r.y), p.z/(r.z*r.z)));
  return k0*(k0-1)/k1;
}
static v3 rotx(v3 p, float a) { float c = cosf(a), s = sinf(a); return V(p.x, c*p.y - s*p.z, s*p.y + c*p.z); }
static v3 rotz(v3 p, float a) { float c = cosf(a), s = sinf(a); return V(c*p.x - s*p.y, s*p.x + c*p.y, p.z); }

static float sdf(v3 p) {
  if (scene == 0) {            // bubble cluster: one big front bubble, big ones around it
    float d = len(sub(p, V(0, -.02f, -.25f))) - .50f;
    for (int i = 0; i < 7; i++) {
      float ang = i*.8976f + 1.5708f, rr = (i == 0) ? .36f : .38f + .03f*((i*3) % 3 - 1);
      v3 c = V(.60f*cosf(ang), .52f*sinf(ang), .12f + .05f*((i*5) % 3));
      float e = len(sub(p, c)) - rr;
      float h = clampf(.5f + .5f*(e - d)/.04f, 0, 1);
      d = e*(1-h) + d*h - .04f*h*(1-h);
    }
    return d;
  } else if (scene == 1) {     // clear bubble
    return len(p) - .82f;
  } else if (scene == 3) {     // a trio of loose bubbles
    float d = len(sub(p, V(-.36f, .02f, 0))) - .50f;
    float e2 = len(sub(p, V(.42f, -.20f, .15f))) - .36f; if (e2 < d) d = e2;
    float e3 = len(sub(p, V(.30f, .48f, .25f))) - .20f; if (e3 < d) d = e3;
    return d;
  } else {                     // three thin curved glass discs, fanned like a twist
    float d = 1e9f;
    for (int i = 0; i < 3; i++) {
      v3 o = V(-.08f + .08f*i, .40f - .40f*i, 0);
      v3 q = rotz(rotx(sub(p, o), .75f + .12f*i), -.30f + .22f*i);
      q.y += .22f*(q.x*q.x);                            // bend each disc into a shallow curve
      float e = sd_ellipsoid(q, V(.86f, .05f, .50f)) * .7f;
      if (e < d) d = e;
    }
    return d;
  }
}
static v3 normal(v3 p) {
  float e = 1e-3f;
  return nrm(V(sdf(add(p, V(e,0,0))) - sdf(sub(p, V(e,0,0))),
               sdf(add(p, V(0,e,0))) - sdf(sub(p, V(0,e,0))),
               sdf(add(p, V(0,0,e))) - sdf(sub(p, V(0,0,e)))));
}
// soft studio environment: warm white above, pale sky at the horizon, peach light below
static v3 env(v3 d) {
  v3 top = hex(0xFFFDF8), hor = hex(0xF3E6D6), low = hex(0xF6D6BE);
  v3 c = d.y > 0 ? mixv(hor, top, powf(d.y, .5f)) : mixv(hor, low, powf(-d.y, .6f));
  c = mixv(c, hex(0xD9DDEB), smoothf(.4f, 1.f, fabsf(d.x))*.35f);
  float box = smoothf(.78f, .95f, dot(d, nrm(V(-.55f, .55f, -.62f))));
  float sun = smoothf(.85f, .98f, dot(d, nrm(V(.3f, .75f, -.6f))));
  return add(add(c, mul(V(1,1,1), box*.7f)), mul(hex(0xFFE7C2), sun*.6f));
}
static v3 film(float phase) {
  v3 k[5] = { hex(0xFFEBC4), hex(0xCADFFA), hex(0xDFD2F7), hex(0xFFDFCB), hex(0xCDEEF0) };
  float f = phase - floorf(phase); f *= 5; int i = (int)f; float t = f - i;
  v3 f2 = mixv(k[i % 5], k[(i + 1) % 5], t*t*(3 - 2*t)); return add(V(1,1,1), mul(sub(f2, V(1,1,1)), 1.6f));
}
static v3 pastel(float ph) {   // mint, baby blue, lavender, baby pink
  v3 k[4] = { hex(0xD4F5E7), hex(0xD2E5FC), hex(0xE6DBFA), hex(0xFBD8E7) };
  float f = ph - floorf(ph); f *= 4; int i = (int)f; float t = f - i;
  return mixv(k[i % 4], k[(i + 1) % 4], t*t*(3 - 2*t));
}
static v3 refr(v3 I, v3 N, float eta) {
  float k = 1 - eta*eta*(1 - dot(N, I)*dot(N, I));
  return k < 0 ? V(0,0,0) : nrm(sub(mul(I, eta), mul(N, eta*dot(N, I) + sqrtf(k))));
}
static void shade(v3 p, v3 n, v3 rd, v3 *col, float *alpha) {
  v3 vw = mul(rd, -1);
  float c = clampf(dot(n, vw), 0, 1), e = 1 - c;
  v3 R = sub(rd, mul(n, 2*dot(rd, n)));
  v3 h = nrm(add(nrm(V(-.55f, .55f, -.62f)), vw));
  float sp = clampf(dot(n, h), 0, 1);
  float spec = powf(sp, 260.f)*1.2f + powf(sp, 30.f)*.08f;
  float spec2 = powf(clampf(dot(n, nrm(add(nrm(V(.5f, -.5f, -.7f)), vw))), 0, 1), 200.f)*.45f;
  if (scene == 2) e = powf(e, .6f);   // thin discs: spread the edge colour across the face
  float rimW = smoothf(.88f, 1.f, e);
  float band = smoothf(.25f, .8f, e) * (1 - smoothf(.9f, 1.f, e));
  float line = smoothf(.55f, .82f, e) * (1 - smoothf(.93f, 1.f, e));
  v3 irid = film(1.8f*e + .45f*p.y + .3f*p.x);
  // soap-film tint that drifts over the whole bubble: blue up-left, lilac, pink low-right
  // side light: cool blue-violet on the left edge, pink-peach on the right, as in the reference
  float side = clampf(n.x*.5f + .5f, 0, 1);
  float vert = clampf(n.y*.5f + .5f, 0, 1);
  v3 tint = mixv(mixv(hex(0xC6D7FA), hex(0xD8E4FC), smoothf(.1f, .55f, side)), mixv(hex(0xE2D8FA), hex(0xF8DCEA), smoothf(.85f, 1.f, side)), smoothf(.55f, .85f, side));
  tint = mixv(tint, pastel(.6f*e + .55f*(p.x - p.y) + .25f*sinf(3.6f*p.x + 2.2f*p.y + 1.3f) + .15f*sinf(5.f*p.y - 3.f*p.x)), .75f);
  float low = smoothf(.3f, -.9f, p.y);
  v3 body = mixv(mixv(env(R), hex(0xFFF7EA), .85f), tint, .45f + .50f*powf(e, 1.2f));
  v3 cc = mixv(body, mixv(hex(0xCBD3F4), tint, .5f), band*.4f);
  float ring = smoothf(.45f, .62f, e) * (1 - smoothf(.62f, .80f, e));
  cc = mixv(cc, V(1,1,1), ring*.25f);
  cc = mixv(cc, irid, line*.6f);
  cc = mixv(cc, V(1,1,1), rimW*.45f);
  // lavender wash fading to white, in a few places (varies with position so each bubble differs)
  float patch = smoothf(.15f, .75f, dot(n, nrm(V(-.55f, -.6f, -.58f))))
              * smoothf(-.2f, .6f, sinf(4.1f*p.x + 2.3f*p.y + 1.7f) * .5f + sinf(3.3f*p.y - 2.7f*p.x) * .5f);
  cc = mixv(cc, mixv(hex(0xD2D3F6), hex(0xF6F7FF), smoothf(.2f, .95f, e)), patch*.68f);
  // thin bright sheen tracing the inside of the curve where the wash is
  float sheen = smoothf(.80f, .845f, e) * (1 - smoothf(.845f, .89f, e)) * smoothf(.2f, .7f, patch + .25f*smoothf(0, .6f, -n.x - n.y));
  cc = mixv(cc, V(1,1,1), sheen);
  cc = add(cc, mul(V(1,1,1), spec*1.2f + spec2));
  float a = sheen*.5f + patch*.18f + (scene == 2 ? .10f : .32f) + .45f*powf(e, 1.5f) + .10f*band + .22f*line + .62f*rimW + spec + spec2*.6f + .06f*low;
  *col = V(clampf(cc.x,0,1), clampf(cc.y,0,1), clampf(cc.z,0,1));
  *alpha = clampf(a, 0, 1);
}
int main(int argc, char **argv) {
  if (argc < 5) return 1;
  scene = !strcmp(argv[1], "blob") ? 0 : !strcmp(argv[1], "bubble") ? 1 : !strcmp(argv[1], "trio") ? 3 : 2;
  int W = atoi(argv[2]), H = atoi(argv[3]), SS = 3;
  float aspect = (float)W/H, scale = scene == 0 ? 1.22f : scene == 2 ? 1.15f : scene == 3 ? 1.12f : 1.18f;
  unsigned char *out = malloc((size_t)W*H*4);
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
    float r = 0, g = 0, b = 0, a = 0;
    for (int sy = 0; sy < SS; sy++) for (int sx = 0; sx < SS; sx++) {
      float u = ((x + (sx+.5f)/SS) / W * 2 - 1) * aspect * scale;
      float v = -((y + (sy+.5f)/SS) / H * 2 - 1) * scale;
      v3 ro = V(u, v, -3), rd = V(0, 0, 1);
      float t = 0; int hit = 0;
      for (int i = 0; i < 200; i++) { float d = sdf(add(ro, mul(rd, t))); if (d < 1e-4f) { hit = 1; break; } t += d*.9f; if (t > 6) break; }
      if (hit) { v3 p = add(ro, mul(rd, t)), c; float al; shade(p, normal(p), rd, &c, &al);
        r += c.x*al; g += c.y*al; b += c.z*al; a += al; }
    }
    float n = (float)(SS*SS); unsigned char *o = out + ((size_t)y*W + x)*4;
    if (a > 0) { o[0] = (unsigned char)(clampf(r/a,0,1)*255); o[1] = (unsigned char)(clampf(g/a,0,1)*255); o[2] = (unsigned char)(clampf(b/a,0,1)*255); }
    else o[0] = o[1] = o[2] = 0;
    o[3] = (unsigned char)(clampf(a/n, 0, 1)*255);
  }
  FILE *f = fopen(argv[4], "wb"); fwrite(out, 1, (size_t)W*H*4, f); fclose(f); return 0;
}
