// damned_waters/engine/src/shaders.cpp
// Purpose: the look of the game.
// CHARACTER lighting model (the "drowned house" recipe):
//   material-in-a-vertex   one uber-shader, procedural detail per material
//   procedural surfaces    marbling, black veins, bruises, mud, old blood, weave,
//                          sampled in SURFACE space so detail sticks to the body
//   bump from noise        surface-gradient bumps: pores, felt, cracks, fibres
//   wet vs dry             gloss comes from a wetness mask, never uniform
//   wrapped diffuse + SSS  flesh lets light bleed; cloth stays flat and matte
//   room lights            the same lights the Blender plates were rendered with
//   cold rim + fog         characters separate from the dark, then sink into it
// PLATE writes the pre-rendered depth into the depth buffer (see game/..).
#include "dw/shaders.hpp"

namespace dw::shaders {

// Skinned bodies (u_skin = 1) blend four joint matrices per vertex (GPU skinning); rigid
// parts and rebuilt tubes (u_skin = 0) use the model matrix alone.
const char* CHAR_VS = R"(#version 330
in vec3 vertexPosition; in vec3 vertexNormal; in vec2 vertexTexCoord; in vec4 vertexTangent; in vec4 vertexColor;
in vec4 vertexBoneIds; in vec4 vertexBoneWeights; in vec2 vertexTexCoord2;
uniform mat4 mvp; uniform mat4 matModel; uniform mat4 matNormal;
uniform mat4 boneMatrices[48]; uniform int u_skin;
uniform mat4 u_lay;   // a sculpted gun or item: how it was turned after its maps were baked
out mat3 vTurn; out vec2 vUv;   // baked parts (material 100 and up): rest pose -> world, and where on their maps
out vec3 vWorld; out vec3 vNormal; out vec3 vRestN; out vec3 vSurf; out vec3 vRest; out vec4 vColor; out float vAo; out float vAux; flat out int vMat;
flat out int vRegion;
void main() {
    vRest = vertexPosition;   // where this is on the body at rest (skinned parts: metres, feet at 0)
    vRegion = int(vertexTexCoord2.x + 0.5);   // which body region (anatomy.hpp): cut-off regions are not drawn
    vAux = vertexTangent.w;   // the material's spare per-vertex value (hair: how thinned-out toward its edge)
    vRestN = vertexNormal;   // before skinning: which way the surface faces in pattern space (knit columns)
    vec4 pos = vec4(vertexPosition, 1.0);
    vec3 nrm = vertexNormal;
    mat3 turn = mat3(1.0);
    if (u_skin == 1) {
        mat4 S = boneMatrices[int(vertexBoneIds.x)] * vertexBoneWeights.x + boneMatrices[int(vertexBoneIds.y)] * vertexBoneWeights.y
               + boneMatrices[int(vertexBoneIds.z)] * vertexBoneWeights.z + boneMatrices[int(vertexBoneIds.w)] * vertexBoneWeights.w;
        pos = S * pos;
        nrm = mat3(S) * nrm;
        turn = mat3(S);
    }
    vTurn = mat3(matNormal) * turn * mat3(u_lay);
    vUv = vec2(vertexTexCoord.y, vertexTexCoord2.y);
    vWorld = (matModel * pos).xyz;
    vNormal = normalize(mat3(matNormal) * nrm);
    vSurf = vertexTangent.xyz;
    vColor = vertexColor;
    vMat = int(vertexTexCoord.x + 0.5);
    vAo = vMat >= 100 ? 1.0 : vertexTexCoord.y;   // (a baked part's occlusion is in its maps)
    gl_Position = mvp * pos;
})";

const char* CHAR_FS = R"(#version 330
in mat3 vTurn; in vec2 vUv;
// A sculpted part's maps (tools/characters/sculpt.py): colour (a: cut-outs), the way its surface faces
// at rest, and occlusion, roughness, metal, flesh (how far light gets into it).
uniform sampler2D u_tColor; uniform sampler2D u_tFacing; uniform sampler2D u_tSurface;
uniform int u_rope;   // 1 while the strands drawn have the loc tile bound (tools/art/locs.py)
// The room's own light ("lighting": "physical"): a small picture of all round the shot, blurred down its
// mips, for bounce and reflections; and for the first four lamps, how much of each reaches every spot of
// the room at four heights (the window bars' shadows, in the air), so a beam sweeps over whoever walks
// through it. Both from the set builder (render_rooms.py).
uniform int u_physical; uniform sampler2D u_probe; uniform float u_probeGain;
uniform sampler2D u_grid; uniform vec4 u_gridBox; uniform int u_gridOn;
// What hangs in the air of this view between the lens and the painting (tools/pipeline/mist.py): the light, as its square root,
// and how far off the painting is there, as a share of u_mistReach. Over somebody lies the share of it that is in front of them.
uniform sampler2D u_mist; uniform mat4 u_mistVP; uniform float u_mistReach; uniform int u_mistOn;
in vec3 vWorld; in vec3 vNormal; in vec3 vRestN; in vec3 vSurf; in vec3 vRest; in vec4 vColor; in float vAo; in float vAux; flat in int vMat;
flat in int vRegion;
uniform int u_skin;     // 1: a skinned body part, so vRest is a place on the standing body
uniform float u_drowned;   // 1 while drawing one of the Drowned: all they wear is soaked and fouled
uniform int u_hidden;   // a bit per body region that has been shot away: its skin and clothes vanish
uniform vec3 u_camPos; uniform int u_lightCount;
uniform vec4 u_lightPos[8]; uniform vec4 u_lightCol[8]; uniform vec4 u_lightDir[8];
uniform vec3 u_fill;   // a soft light from the camera's side, where the room leaves him dark
uniform float u_wet;   // 1 out in the rain: whatever faces the sky is wet
uniform vec3 u_ambTop; uniform vec3 u_ambBottom; uniform vec3 u_rim; uniform vec3 u_fog; uniform vec2 u_fogRange;
// What bare metal mirrors: the surroundings as a gradient from the floor (bottom) to the ceiling (top).
uniform vec3 u_envTop; uniform vec3 u_envBottom;
uniform float u_softbox;   // > 0: each light is a big studio softbox, mirrored whole in bare metal (product shots)
// Shadows: depth maps of the characters seen from up to two lights (bound as the material's maps 1
// and 2), each light's view-projection, and which light each belongs to (-1 = none this frame).
uniform sampler2D texture1; uniform sampler2D texture2;
uniform mat4 u_shadowVP[2]; uniform int u_shadowLight[2];
uniform int u_depthOnly;   // 1 while drawing those depth maps: nothing to shade
// The detail maps (dw/detail.hpp): small tiling stamps of real surfaces. R, G the surface's slope,
// B tone (0.5 = the material's own colour), A gloss. u_dTile: metres of surface a tile covers.
uniform sampler2D u_dSkin, u_dLeather, u_dDenim, u_dCotton, u_dWalnut, u_dMetal;
uniform float u_dTile[6];
// His face (character_face.cpp): 1 while drawing the part that has one, whose vertex colour then says how its normals turned; where
// his eyes are at rest (half the way between them, their height, their depth); how hard his brow is knit and raised, his eyes narrowed (left, right).
uniform int u_face;   // 0 no face, 1 its skin, 2 an eyeball, 3 teeth, 4 lashes
uniform vec4 u_eyes; uniform vec4 u_crease;
layout(location = 0, index = 0) out vec4 finalColor;
layout(location = 0, index = 1) out vec4 lets;   // a stain's second answer: how much of the painting under it still shows, colour by colour (Effects::draw_stains)

float hash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
float noise(vec3 x) {
    vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
               mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
}
float fbm(vec3 p) { float a = 0.5, s = 0.0; for (int i = 0; i < 5; i++) { s += a * noise(p); p *= 2.03; a *= 0.5; } return s; }
float ridge(vec3 p) { return 1.0 - abs(noise(p) * 2.0 - 1.0); }   // 1 along thin winding lines
vec3 lin(vec3 c) { return pow(c, vec3(2.2)); }
// How much of a light reaches P (0 = in shadow): compare P's depth from the light with the nearest
// character surface the light sees there, over a 3 x 3 patch so shadow edges are soft.
float shadowIn(sampler2D sm, mat4 vp, vec3 P) {
    vec4 q = vp * vec4(P, 1.0);
    if (q.w <= 0.0) return 1.0;
    vec3 c = q.xyz / q.w * 0.5 + 0.5;
    if (c.x <= 0.0 || c.x >= 1.0 || c.y <= 0.0 || c.y >= 1.0 || c.z >= 1.0) return 1.0;
    vec2 t = 1.25 / vec2(textureSize(sm, 0));
    float lit = 0.0;
    for (int x = -1; x <= 1; x++)
        for (int y = -1; y <= 1; y++) lit += step(c.z - 0.0012, texture(sm, c.xy + vec2(x, y) * t).r);
    return lit / 9.0;
}
// Filmic tone curve (the ACES fit): mid-grey stays put, highlights roll off softly instead of
// clipping, as in the Cycles-rendered rooms the characters stand in.
// Blender's own film curve (AgX, medium high contrast; the fit is after B. Wrensch, the look measured
// against Blender's output): people and painting come off the same roll of film. Returns display values.
vec3 agx(vec3 v) {
    v = mat3(0.842479062253094, 0.0423282422610123, 0.0423756549057051, 0.0784335999999992, 0.878468636469772, 0.0784336,
             0.0792237451477643, 0.0791661274605434, 0.879142973793104) * max(v, 0.0);
    v = (clamp(log2(max(v, vec3(1e-10))), -12.47393, 4.026069) + 12.47393) / 16.5;
    vec3 a = v * v, b = a * a;
    v = clamp(15.5 * b * a - 40.14 * b * v + 31.96 * b - 6.868 * a * v + 0.4298 * a + 0.1191 * v - 0.00232, 1e-5, 1.0);
    v = 0.722 * pow(v / 0.722, vec3(1.33));
    float l = dot(v, vec3(0.2126, 0.7152, 0.0722));
    v = l + (v - l) * 0.942;
    return clamp(mat3(1.19687900512017, -0.0528968517574562, -0.0529716355144438, -0.0980208811401368, 1.15190312990417, -0.0980434501171241,
                      -0.0990297440797205, -0.0989611768448433, 1.15107367264116) * v, 0.0, 1.0);
}
vec3 probe(vec3 d, float lod) {   // the light from that way (lod 0 sharp .. 6 a hemisphere's worth)
    vec2 uv = vec2(atan(d.x, -d.z) / 6.2831853 + 0.5, 0.5 - asin(clamp(d.y, -1.0, 1.0)) / 3.14159265);
    vec3 e = textureLod(u_probe, uv, lod).rgb;
    return e * e * 16.0 * u_probeGain;                        // (stored as the square root of a sixteenth)
}
vec4 reaching(vec3 P) {   // how much of each of the first four lamps gets here
    vec2 q = (P.xz - u_gridBox.xy) / (u_gridBox.zw - u_gridBox.xy);
    q = clamp(q, vec2(0.004), vec2(0.996));
    float h = clamp((P.y - 0.15) / 0.55, 0.0, 3.0), a = floor(h);   // layers at 0.15, 0.7, 1.25, 1.8 m
    vec4 lo = texture(u_grid, vec2(q.x, (a + q.y) / 4.0)), hi = texture(u_grid, vec2(q.x, (min(a + 1.0, 3.0) + q.y) / 4.0));
    return mix(lo, hi, h - a);
}
vec3 filmic(vec3 x) { x *= 0.72; return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0); }
// Hand knitting on a plane (metres): u runs across the stitch columns, v up the rows. Columns of
// "V" stitches, and every 12 columns a 4-column rope cable framed by sunken purl channels.
// Returns loop height 0..1; `aa` fades it to its average once a stitch is smaller than a pixel.
float knit(vec2 q, float aa) {
    vec2 g = q * vec2(95.0, 120.0);                        // chunky yarn: ~10.5 mm columns, ~8 mm rows
    float cx = fract(g.x) - 0.5;
    float y = fract(g.y - abs(cx) * 0.9);                  // each stitch is a V: its legs climb outward
    float st = (1.0 - abs(abs(cx) * 4.0 - 1.0)) * sin(3.14159 * y);
    float c = mod(g.x, 12.0);
    if (c > 1.0 && c < 5.0) {                              // the cable: two ropes crossing every 7 rows
        float cu = (c - 1.0) / 4.0, s = sin(6.2832 * g.y / 7.0) * 0.26;
        float rope = max(1.0 - abs(cu - 0.5 - s) / 0.24, 1.0 - abs(cu - 0.5 + s) / 0.24);
        st = clamp(rope, 0.0, 1.0) * (0.8 + 0.2 * sin(3.14159 * fract(g.y * 2.0)));
    } else if (c < 1.0 || (c > 5.0 && c < 6.0)) st *= 0.3;   // purl channels either side
    return mix(0.45, st, aa);
}
// Surface-gradient bump (Mikkelsen): perturb N by a height field's change across the screen
// (hs: per pixel right, per pixel up).
vec3 bumpS(vec3 N, vec2 hs, float k) {
    vec3 dpx = dFdx(vWorld), dpy = dFdy(vWorld);
    vec3 r1 = cross(dpy, N), r2 = cross(N, dpx);
    float det = dot(dpx, r1);
    if (abs(det) < 1e-10) return N;
    return normalize(N - k * sign(det) * (hs.x * r1 + hs.y * r2) / abs(det));
}
vec3 bumpN(vec3 N, float h, float k) { return bumpS(N, vec2(dFdx(h), dFdy(h)), k); }
// A detail map laid on a body with no UVs: stamped down each axis of the rest pose (three flat
// projections) and blended by which way the surface faces there. gW: the three weights; gQx, gQy:
// how the rest position changes across the screen (taken once, before any branch, so the lookups
// pick their mip level safely inside the material branches).
vec3 gW, gQx, gQy;
// One projection's slope (the map's R, G as a normal) as height change across the screen, in metres.
vec2 stampSlope(vec4 t, vec2 dx, vec2 dy) {
    vec2 n = t.rg * 2.0 - 1.0;
    vec2 g = vec2(-n.x, n.y) / sqrt(max(1.0 - dot(n, n), 0.05));   // (the image's rows run down: v is flipped)
    return vec2(dot(g, dx), dot(g, dy));
}
// Returns tone (x: 1 = unchanged) and gloss (y: 0..1); adds the stamp's slope to `hs` (for bumpS).
vec2 stamp(sampler2D t, vec3 q, float tile, inout vec2 hs) {
    vec3 u = q / tile, ux = gQx / tile, uy = gQy / tile;
    vec4 a = textureGrad(t, u.zy, ux.zy, uy.zy), b = textureGrad(t, u.xz, ux.xz, uy.xz), c = textureGrad(t, u.xy, ux.xy, uy.xy);
    hs += gW.x * stampSlope(a, gQx.zy, gQy.zy) + gW.y * stampSlope(b, gQx.xz, gQy.xz) + gW.z * stampSlope(c, gQx.xy, gQy.xy);
    vec4 m = a * gW.x + b * gW.y + c * gW.z;
    return vec2(m.b * 2.0, m.a);
}

void main() {
    if (((u_hidden >> vRegion) & 1) != 0) discard;   // per triangle, so the cut edge is torn, not clean
    // Hair ribbons (wet long hair) thin out toward their edges and ends into single hairs: streaks
    // along the ribbon, each dropping out at its own point.
    if (vMat == 37 && vAux > 0.0 && hash(vec3(floor(fract(vSurf.x) * 26.0), floor(vSurf.y * 7.0), floor(vSurf.z * 50.0))) < smoothstep(0.25, 1.0, vAux) * 1.05) discard;
    if (u_depthOnly == 1 && vMat >= 100) {
        if (texture(u_tColor, vUv).a < 0.35) discard;
        finalColor = vec4(1.0);
        return;
    }
    if (u_depthOnly == 1) {   // a shadow map: only depth matters (thinned hair casts thinned shadows)
        if (vMat == 8 && vAux > 0.0 && hash(floor(vec3(vSurf.x * 1400.0, vSurf.y * 380.0, vSurf.z * 1400.0))) < vAux) discard;
        // Locs let half the light through: every other texel of the map, which the 3 x 3 lookup
        // blurs into a soft half shadow on his brow and shoulders.
        // Locs let light through: a stable dapple of gaps along each rope (in its own space, so it
        // moves with the hair, not with the screen: a screen-space checker crawled as static over him).
        if (vMat == 35 && hash(vec3(floor(vSurf.y * 55.0), floor(fract(vSurf.x) * 3.0), floor(vSurf.z))) < 0.45) discard;
        finalColor = vec4(1.0);
        return;
    }
    gQx = dFdx(vSurf); gQy = dFdy(vSurf);
    gW = pow(abs(normalize(vRestN)), vec3(4.0));
    gW /= max(gW.x + gW.y + gW.z, 1e-4);
    vec2 hs = vec2(0.0); float sk = 0.0;   // a detail map's slope, and how strongly it bumps the surface
    // How sharply the surface turns here (1 / metres): high along a hard part's bevelled edges,
    // which is where a carried gun's finish rubs through and its steel polishes bright.
    float turn = length(fwidth(normalize(vNormal))) / max(length(fwidth(vWorld)), 1e-6);
    float edge = smoothstep(90.0, 380.0, turn);
    vec3 N = normalize(vNormal);
    if (!gl_FrontFacing) N = -N;   // cloth is single-skinned: light both sides
    vec3 Ng = N;                    // the true surface normal, before any bump: shadow lookups push out along it
    vec3 V = normalize(u_camPos - vWorld);
    vec3 p = vSurf;
    float up = u_skin == 1 ? vRest.y : 1.0;   // metres above his soles at rest (things he carries: clear of the mud)
    bool baked = vMat >= 100;
    float crease = 0.0;       // a line his face is folding into here (0..1)
    float rough = 0.6, flesh = 0.0, occ = 1.0, mirror = 0.0;   // a baked part's surface, from its maps
    vec3 albedo = lin(vColor.rgb);
    float spec = 0.04, gloss = 12.0, wrap = 0.2, h = 0.0, bk = 0.0, rim = 0.2;
    vec3 bleed = vec3(1.0);   // how far light creeps past the shadow's edge, per colour (skin: red furthest)
    float vAoRope = 1.0;   // a loc's own creases
    float metal = 0.0;   // how much of the surroundings the surface mirrors (bare metal)
    vec3 sss = vec3(0.0);
    float thick = 0.0, cover = 0.0;   // blood on a floor: how deep it lies, and where it lies at all
    vec3 strand = vec3(0.0); float aniso = 0.0;   // hair: the strand's direction and the strength of its sheen
    float fogf = smoothstep(u_fogRange.x, u_fogRange.y, length(u_camPos - vWorld));
    int mat = vMat;
    if (baked) {
        mat = -1;   // (none of the painted-on materials below)
        vec4 c = texture(u_tColor, vUv), f = texture(u_tSurface, vUv);
        if (c.a < 0.35) discard;
        albedo = lin(c.rgb) * (u_face == 1 ? vec3(1.0) : vColor.rgb);
        occ = u_face == 3 ? mix(1.0, 0.10, smoothstep(-0.006, 0.026, vRest.z - u_eyes.z)) : f.r; rough = clamp(f.g, 0.06, 1.0);     // (teeth: baked behind shut lips, black; here lit from the front, dark to the back)
        mirror = f.b > 0.96 ? 1.0 : 0.0; flesh = mirror > 0.5 ? 0.0 : f.b;
        if (u_face == 3) {   // teeth: ivory, a little darker toward the gum they stand in
            float root = smoothstep(0.0085, 0.0125, (vRest.y - u_crease.x) * u_crease.y);
            albedo = mix(vec3(0.84, 0.77, 0.66), vec3(0.20, 0.075, 0.062), root);
            flesh = root * 0.6; rough = 0.28; mirror = 0.0;
        }
        if (u_face == 2) {   // his eyes: no eye's white is white. The lids and the corners shade it, wherever he looks; and they are wet
            vec3 e = vRest - vec3(sign(vRest.x) * u_eyes.x, u_eyes.yz);
            float up = atan(e.y, length(e.xz)), side = abs(atan(e.x, -e.z)), white = smoothstep(0.06, 0.22, dot(albedo, vec3(0.33)));
            occ = mix(0.35, 1.0, smoothstep(0.30, -0.06, up)) * mix(0.60, 1.0, smoothstep(-0.50, -0.22, up)) * mix(1.0, 0.55, smoothstep(0.35, 0.85, side) * white);
            albedo *= mix(vec3(1.0), vec3(1.0, 0.90, 0.88) * mix(vec3(1.0), vec3(1.0, 0.84, 0.80), smoothstep(0.35, 0.85, side)), white);
            rough = 0.10; flesh = 0.15; mirror = 0.0;
        }
        vec3 n = u_face == 2 || u_face == 3 ? normalize(vRestN) : texture(u_tFacing, vUv).rgb * 2.0 - 1.0;
        // From afar the map's finest detail averages out: the average of normals that disagree is shorter
        // than one of them, and by how much says how rough they look together (Toksvig). No sparkle.
        float len = clamp(length(n), 0.3, 1.0);
        rough = clamp(sqrt(rough * rough + 0.55 * (1.0 - len) / len), 0.06, 1.0);
        if (u_face == 1) {
            n += (vColor.rgb * 255.0 - 128.0) / 100.0 * len;
            // The lines a face folds along, there for as long as it folds: two between the brows, some across the forehead, a fan
            // at the corner of each eye. (Heights in metres; q: millimetres from the bridge of his nose.)
            vec3 q = (vRest - vec3(0.0, u_eyes.y, 0.0)) * 1000.0;
            float ax = abs(q.x), wob = noise(vRest * 160.0) - 0.5, line = 0.0;
            line += u_crease.x * exp(-pow((ax - 5.5 - 1.2 * wob - 0.05 * q.y) / 1.0, 2.0)) * smoothstep(2.0, 9.0, q.y) * smoothstep(31.0, 17.0, q.y);
            line += 0.7 * u_crease.x * exp(-pow((q.y - 3.5 - 1.5 * wob) / 1.1, 2.0)) * smoothstep(9.0, 3.0, ax);
            for (int i = 0; i < 3; ++i) line += 0.75 * u_crease.y * exp(-pow((q.y - 33.0 - 8.5 * float(i) - 3.0 * wob + 0.004 * ax * ax) / 1.2, 2.0)) * smoothstep(42.0, 24.0, ax);
            float side = q.x < 0.0 ? u_crease.z : u_crease.w;                          // (his left is -x)
            vec2 f = vec2(ax - u_eyes.x * 1000.0 - 15.0, q.y - 1.0);
            float fan = atan(f.y, max(f.x, 0.01));
            line += side * smoothstep(1.0, 5.0, f.x) * smoothstep(20.0, 9.0, f.x) * smoothstep(0.9, 0.5, abs(fan)) * pow(0.5 + 0.5 * cos(fan * 13.0 + wob), 4.0) * 0.7;
            line *= step(vRest.z, u_eyes.z + 0.03);
            crease = line;
        }
        N = normalize(vTurn * n);
        if (!gl_FrontFacing) { N = -N; if (u_face != 1 && u_face != 4) albedo *= 0.35; }     // (a coat's lining is dark; the fold at the corner of a mouth isn't)
    }
    if (u_face == 1) { N = bumpN(N, -crease, 0.0011); occ *= 1.0 - 0.38 * min(crease, 1.0); }
    // Seen from the inside, a body is meat: a torn scalp, a split, the far side of a cut.
    bool skinlike = mat == 1 || mat == 2 || mat == 20 || mat == 23 || mat == 24;
    if (!gl_FrontFacing && skinlike) { mat = 12; albedo = lin(vec3(0.13, 0.03, 0.03)); }
    if (!gl_FrontFacing && mat == 8) albedo *= 0.5;   // the underside of hair (lashes, a brow's edge) is just darker hair
    if (!gl_FrontFacing && (mat == 3 || mat == 4 || mat == 5 || mat == 6 || mat == 7 || mat == 27 || mat == 28 || mat == 32 ||
                            mat == 33 || mat == 34)) albedo *= 0.35;   // inside a garment
    if (mat == 13) { finalColor = vec4(pow(vec3(0.0009, 0.0002, 0.0002) + u_fog * fogf * 0.5, vec3(1.0 / 2.2)), 1.0); return; }   // voids: throats, wounds
    if (mat == 36) {   // a lit lens: brightest at its centre, facing you
        float face = max(dot(N, V), 0.0);
        finalColor = vec4(pow(albedo * (1.2 + 2.2 * face * face), vec3(1.0 / 2.2)), 1.0);
        return;
    }
    if (mat == 1) {            // living skin: fine furrows and pores (the skin stamp), blotchy, a sheen broken up by them
        vec2 d = stamp(u_dSkin, p, u_dTile[0], hs); sk = 0.9;
        albedo *= mix(0.9, 1.06, fbm(p * 40.0)) * mix(1.0, d.x, 0.4);
        h = fbm(p * 70.0); bk = 0.0004;
        float fres = pow(1.0 - max(dot(N, V), 0.0), 3.0);
        spec = (0.05 + 0.14 * fres) * mix(0.35, 1.35, d.y); gloss = mix(9.0, 30.0, d.y); wrap = 0.42; rim = 0.16;
        sss = albedo * vec3(1.1, 0.42, 0.3);
    } else if (mat == 2) {     // drowned skin: weeks in the canal
        // Waterlogged skin wrinkles like fingers left in the bath: the skin stamp, swollen to twice
        // its size and cut deep.
        vec2 d = stamp(u_dSkin, p, u_dTile[0] * 2.2, hs); sk = 1.3;
        albedo *= mix(0.8, 1.08, fbm(p * 8.0)) * mix(1.0, d.x, 0.7);
        // What the water does to colour. Wax: pale, yellowed fat showing through in patches.
        // Livor: blood settled dark purple, in blotches and low on the body. Rot: green going to
        // black, worst over the belly and up the neck, where it starts.
        float wax = smoothstep(0.5, 0.72, fbm(p * 4.3 + 21.0));
        albedo = mix(albedo, albedo * vec3(1.25, 1.2, 0.92) + vec3(0.02, 0.02, 0.008), wax * 0.6);
        float livor = max(smoothstep(0.52, 0.74, fbm(p * 3.1 + 5.0)), (1.0 - smoothstep(0.1, 0.95, vWorld.y)) * 0.6);
        albedo = mix(albedo, lin(vec3(0.3, 0.17, 0.27)), livor * 0.6);
        float belly = exp(-pow((up - 1.08) / 0.2, 2.0)) + 0.6 * exp(-pow((up - 1.46) / 0.07, 2.0));
        float rot = smoothstep(0.5, 0.72, fbm(p * 3.6 + 9.0) + belly * 0.22);
        albedo = mix(albedo, lin(vec3(0.13, 0.19, 0.12)), rot * 0.75);
        albedo = mix(albedo, lin(vec3(0.05, 0.06, 0.05)), smoothstep(0.66, 0.82, fbm(p * 3.6 + 9.0) + belly * 0.22) * 0.8);
        // Marbling: the vessels under the skin gone dark, and mould spotted along them (the skin
        // stamp's pores and furrows, blown up thirteen times), in patches.
        vec2 unused = vec2(0.0);
        float net = stamp(u_dSkin, p + 3.7, u_dTile[0] * 13.0, unused).x;
        float spots = smoothstep(0.96, 0.86, net);                         // and black mould where they meet
        vec3 q = p * 13.0 + vec3(fbm(p * 5.0) * 4.0);
        float ves = smoothstep(0.93, 0.985, ridge(q));                     // the big vessels, wandering
        float region = smoothstep(0.32, 0.58, fbm(p * 2.4 + 3.0));
        albedo = mix(albedo, lin(vec3(0.09, 0.12, 0.14)), max(ves, spots * 0.8) * region * 0.85);
        // Skin slippage: patches where the outer skin has lifted (pale, loose, wrinkled) and, at
        // their hearts, come away to the raw layer beneath.
        float sl = fbm(p * 5.0 + 11.7) + (fbm(p * 34.0) - 0.5) * 0.1;
        float curl = smoothstep(0.6, 0.63, sl) * (1.0 - smoothstep(0.64, 0.66, sl));
        float raw = smoothstep(0.64, 0.67, sl);
        float wrk = abs(sin(p.y * 190.0 + fbm(p * 26.0) * 6.0));
        albedo = mix(albedo, lin(vec3(0.5, 0.48, 0.4)) * mix(0.7, 1.05, wrk), curl * 0.5);
        albedo = mix(albedo, lin(vec3(0.24, 0.085, 0.07)) * mix(0.3, 1.2, fbm(p * 60.0)) * mix(0.6, 1.0, fbm(p * 17.0)), raw * 0.9);   // the dermis: dark, wet
        float bl = smoothstep(0.86, 0.95, noise(p * 55.0)) * (1.0 - raw) * smoothstep(0.45, 0.6, fbm(p * 7.0 + 2.0));   // gas blisters, in crops
        albedo = mix(albedo, albedo * vec3(1.2, 1.15, 0.9), bl * 0.6);
        // The scream's brows furrow the forehead (vAux: where, from tools/characters/drowned.py).
        float furrow = smoothstep(0.6, 1.0, sin(p.y * 270.0 + fbm(p * 9.0) * 9.0)) * smoothstep(0.4, 1.0, vAux) * smoothstep(0.3, 0.6, fbm(p * 20.0 + 4.0));
        albedo *= 1.0 - 0.22 * furrow;
        // Silt: the canal's mud lies in every crease and on whatever faces up.
        float silt = max(smoothstep(0.85, 0.45, vAo), smoothstep(0.35, 0.9, Ng.y) * smoothstep(0.35, 0.65, fbm(p * 12.0 + 31.0)));
        albedo = mix(albedo, lin(vec3(0.16, 0.13, 0.09)), silt * 0.7);
        // Wet where it weeps (the raw patches) and where water still runs down it in streaks; the
        // rest is dull wax. A small hard glint, not a sheen: slime, not polish.
        float runs = smoothstep(0.55, 0.85, noise(vec3(p.x * 55.0, p.y * 4.0, p.z * 55.0)));
        float wet = max(max(raw, runs * 0.8), smoothstep(0.55, 0.72, fbm(p * 5.0 + 7.0)) * 0.3) * (1.0 - silt * 0.8);
        spec = max(mix(0.03, 0.45, wet), bl * 0.5) * mix(0.6, 1.2, d.y); gloss = max(mix(7.0, 70.0, wet), bl * 80.0);
        h = fbm(p * 70.0) * 0.5 - ves * region * 0.15 + bl * 0.7 - raw * 0.7 + curl * (0.5 + wrk * 0.4) - furrow * 0.4;
        bk = 0.0024; wrap = 0.36; rim = 0.12;
        sss = mix(vec3(0.03, 0.045, 0.035), vec3(0.1, 0.02, 0.015), raw);
    } else if (mat == 3) {     // coroner's sheet: dirty linen, canal mud, old blood; damp patches
        float st = fbm(p * 6.0);
        albedo = mix(albedo, albedo * vec3(0.5, 0.42, 0.3), smoothstep(0.48, 0.72, st));
        albedo = mix(albedo, lin(vec3(0.3, 0.06, 0.05)), smoothstep(0.64, 0.72, fbm(p * 8.0 + 11.0)) * 0.85);
        float weave = sin(p.x * 1400.0) * sin(p.y * 1400.0 + p.z * 1400.0);
        float wr = abs(sin(p.y * 40.0 + fbm(p * 5.0) * 6.0));   // creases running down the cloth
        h = wr * 0.6 + fbm(p * 30.0) * 0.4 + weave * 0.04; bk = 0.004;
        float wet = smoothstep(0.5, 0.7, fbm(p * 4.0 + 2.0));
        spec = mix(0.015, 0.22, wet); gloss = mix(6.0, 40.0, wet); wrap = 0.35; rim = 0.3;
    } else if (mat == 4) {     // waterlogged wool: felted, dull, mud climbing from the hem
        albedo *= mix(0.7, 1.12, fbm(p * 90.0));
        float mud = (1.0 - smoothstep(0.1, 0.75, vWorld.y)) * smoothstep(0.3, 0.6, fbm(p * 5.0));
        albedo = mix(albedo, lin(vec3(0.2, 0.15, 0.09)), mud * 0.85);
        h = fbm(p * 110.0); bk = 0.0015; spec = 0.02; gloss = 6.0; wrap = 0.25;
    } else if (mat == 5) {     // waxed cotton: creases, worn pale at the high points
        float cr = abs(sin(p.y * 22.0 + fbm(p * 4.0) * 4.0));
        albedo *= mix(0.72, 1.12, cr) * mix(0.88, 1.06, fbm(p * 45.0));
        h = cr * 0.7 + fbm(p * 60.0) * 0.3; bk = 0.003; spec = 0.1; gloss = 20.0; wrap = 0.25;
    } else if (mat == 6) {     // denim twill
        vec2 d = stamp(u_dDenim, p, u_dTile[2], hs); sk = 1.4;
        albedo *= mix(1.0, d.x, 0.9) * mix(0.8, 1.12, fbm(p * 14.0));
        h = fbm(p * 35.0); bk = 0.0011; spec = 0.02 + 0.03 * d.y; gloss = 8.0; wrap = 0.2;
    } else if (mat == 7) {     // leather: a soft satin sheen, pebbled grain, a sharper shine only where it's worn smooth
        float worn = smoothstep(0.5, 0.78, fbm(p * 6.0));
        vec2 d = stamp(u_dLeather, p, u_dTile[1], hs); sk = 1.5 * (1.0 - worn * 0.5);
        albedo *= mix(0.85, 1.12, fbm(p * 35.0)) * mix(1.0, 1.22, worn) * mix(1.0, d.x, 0.8);
        h = fbm(p * 26.0); bk = 0.0005;
        spec = mix(0.05, 0.16, worn) * mix(0.5, 1.6, d.y); gloss = mix(10.0, 30.0, worn) * mix(0.7, 1.4, d.y); wrap = 0.25; rim = 0.22;
    } else if (mat == 8) {     // hair: tight curls, matte, a soft rim; thins out toward its edge (vAux)
        if (vAux > 0.0 && hash(floor(vec3(p.x * 1400.0, p.y * 380.0, p.z * 1400.0))) < vAux) discard;   // strand-shaped stipple
        float curl = noise(p * 700.0) * 0.6 + noise(p * 260.0) * 0.4;
        albedo *= mix(0.7, 1.15, curl) * mix(1.0, 0.3, u_drowned); h = curl; bk = 0.00035; spec = 0.02; gloss = 10.0; wrap = 0.35; rim = 0.1;   // (soaked: dark)
    } else if (mat == 9 || mat == 10) {   // wet eyes: the upper lid shades the top of the eyeball; fine red vessels in the white
        albedo *= mix(0.45, 1.0, smoothstep(0.62, 0.05, normalize(vRestN).y));
        if (mat == 9) albedo = mix(albedo, albedo * vec3(1.0, 0.72, 0.68), smoothstep(0.86, 0.97, ridge(p * 900.0 + fbm(p * 300.0) * 2.0)) * 0.6);
        spec = 0.9; gloss = 260.0; wrap = 0.25; rim = 0.1;
    }
    else if (mat == 11) {   // finished metal (blued, black oxide, plated): fine scratches; a dark finish worn through to grey steel on its edges and where it rubs
        vec2 d = stamp(u_dMetal, p, u_dTile[5], hs); sk = 1.0;
        float dark = 1.0 - smoothstep(0.02, 0.16, dot(albedo, vec3(0.33)));   // (only a dark finish shows the steel under it)
        float scratch = smoothstep(1.15, 1.5, d.x);   // (the stamp's scratches are its brightest marks)
        float wear = clamp(edge * 0.55 + scratch * 0.26 + d.y * smoothstep(0.5, 0.8, fbm(p * 11.0)) * 0.12, 0.0, 1.0);
        albedo *= mix(0.7, 1.0, fbm(p * 50.0));
        albedo = mix(albedo, lin(vec3(0.42, 0.43, 0.45)), wear * dark * 0.75);
        spec = mix(0.5, 0.9, wear); gloss = mix(44.0, 85.0, wear) * mix(1.0, 0.7, d.y * (1.0 - edge)); metal = mix(0.1, 0.45, wear * dark);
    }
    else if (mat == 12) {     // raw flesh: fibres, wet
        float fib = abs(sin(p.y * 260.0 + fbm(p * 20.0) * 5.0));
        albedo *= mix(0.55, 1.15, fib); h = fib; bk = 0.0015; spec = 0.75; gloss = 70.0; wrap = 0.5; sss = vec3(0.35, 0.02, 0.02);
        if (u_drowned > 0.5) {   // long dead: not red meat but dark, clotted and brown, wet only in patches
            float clot = smoothstep(0.35, 0.7, fbm(p * 28.0 + 2.0));
            albedo = mix(albedo * vec3(0.42, 0.34, 0.34), lin(vec3(0.12, 0.05, 0.04)), clot * 0.8);
            spec = mix(0.6, 0.12, clot); sss = vec3(0.1, 0.01, 0.01);
        }
    } else if (mat == 14) {   // leeches: ringed, slick
        float rg = sin(p.y * 600.0) * 0.5 + 0.5; albedo *= mix(0.55, 1.1, rg); h = rg; bk = 0.0008; spec = 0.9; gloss = 100.0;
    } else if (mat == 15) { albedo *= mix(0.4, 1.0, fbm(p * 90.0)); spec = 0.04; gloss = 8.0; }
    else if (mat == 16) {     // dead eye: milky, clouded cornea under a wet film
        albedo *= mix(0.8, 1.0, fbm(p * 120.0)) * mix(0.6, 1.15, smoothstep(0.6, 0.0, normalize(vRestN).y));   // the lid's shadow
        albedo = mix(albedo, lin(vec3(0.3, 0.08, 0.07)), smoothstep(0.8, 0.96, ridge(p * 700.0 + fbm(p * 200.0) * 2.0)) * 0.7);   // burst vessels
        albedo = mix(albedo, lin(vec3(0.5, 0.5, 0.36)), smoothstep(0.5, 0.8, fbm(p * 260.0 + 5.0)) * 0.35);                    // yellowed film
        spec = 0.6; gloss = 200.0; wrap = 0.2; rim = 0.1;
        sss = vec3(0.03, 0.035, 0.035);
    } else if (mat == 17) {   // teeth: yellowed, stained at the gumline
        // A row of teeth, not a strip of enamel: a dark gap every tooth's width along the jaw (the
        // rest pose's x), each tooth its own shade. The Drowned's are brown at the gum, some black.
        float along = vRest.x / 0.0078, tooth = floor(along), gap = abs(fract(along) - 0.5) * 2.0;
        float each = hash(vec3(tooth, 3.0, 7.0));
        albedo *= mix(0.7, 1.05, fbm(p * 90.0)) * mix(0.82, 1.06, each) * (1.0 - 0.75 * smoothstep(0.72, 0.98, gap));
        if (u_drowned > 0.5) {
            albedo = mix(albedo, lin(vec3(0.2, 0.13, 0.07)), smoothstep(0.3, 0.75, fbm(p * 140.0 + 5.0)) * 0.7);
            albedo *= mix(1.0, 0.18, step(0.78, each));   // rotted through
        }
        h = fbm(p * 200.0) - smoothstep(0.72, 0.98, gap); bk = 0.0006; spec = 0.35; gloss = 50.0; wrap = 0.3;
    } else if (mat == 18) {   // bone: dirty ivory, pitted, wet
        albedo *= mix(0.78, 1.06, fbm(p * 45.0)); h = fbm(p * 150.0); bk = 0.0012; spec = 0.3; gloss = 35.0; wrap = 0.3;
    } else if (mat == 19) {   // tongue: swollen, papillae, glossy
        albedo *= mix(0.7, 1.15, fbm(p * 60.0)); h = noise(p * 380.0); bk = 0.0009; spec = 0.6; gloss = 70.0; wrap = 0.45;
        sss = vec3(0.25, 0.03, 0.06);
    } else if (mat == 20) {   // intestine: grey-pink, fine vessels, slick
        float ves = smoothstep(0.86, 0.97, 1.0 - abs(fbm(p * 30.0) * 2.0 - 1.0));
        albedo = mix(albedo * mix(0.55, 1.0, fbm(p * 25.0)) * vec3(0.8, 0.62, 0.62), lin(vec3(0.3, 0.05, 0.08)), ves * 0.8);
        albedo = mix(albedo, lin(vec3(0.16, 0.2, 0.13)), smoothstep(0.5, 0.75, fbm(p * 18.0 + 6.0)) * 0.6);   // going green
        h = fbm(p * 90.0); bk = 0.001; spec = 0.8; gloss = 85.0; wrap = 0.5; sss = vec3(0.22, 0.05, 0.05);
    } else if (mat == 21) {   // mussel shell: growth rings, wet, crusted with silt
        float gr = sin(length(p) * 1400.0) * 0.5 + 0.5;
        albedo *= mix(0.82, 1.08, gr) * mix(0.7, 1.0, fbm(p * 200.0)); h = gr; bk = 0.0005; spec = 0.3; gloss = 45.0;
    } else if (mat == 22) {   // canal weed: slimy, light glows through it
        albedo *= mix(0.6, 1.2, fbm(p * 50.0)); spec = 0.5; gloss = 40.0; wrap = 0.6; sss = vec3(0.1, 0.18, 0.05);
    } else if (mat == 23) {   // loose skin: bleached, wrinkled like a washerwoman's fingers, wet
        float wr = abs(sin(p.y * 170.0 + fbm(p * 30.0) * 5.0));
        albedo *= mix(0.5, 1.0, wr) * mix(0.8, 1.05, fbm(p * 70.0)) * vec3(0.8, 0.8, 0.76);
        albedo = mix(albedo, lin(vec3(0.3, 0.2, 0.28)), smoothstep(0.45, 0.7, fbm(p * 14.0 + 3.0)) * 0.5);   // bruised under it
        h = wr; bk = 0.0018; spec = 0.3; gloss = 35.0; wrap = 0.4; sss = vec3(0.1, 0.08, 0.07);
    } else if (mat == 28) {   // chunky cable knit, projected three ways by which way the cloth faces at rest
        vec3 w = pow(abs(normalize(vRestN)), vec3(6.0));
        w /= max(w.x + w.y + w.z, 1e-4);
        float aa = clamp((1.3 - length(fwidth(p)) * 260.0) / 0.8, 0.0, 1.0);   // (stitches under ~3 pixels: their average)
        float k = knit(p.xy, aa) * w.z + knit(p.zy, aa) * w.x + knit(p.xz, aa) * w.y;
        albedo *= mix(0.66, 1.05, k) * mix(0.93, 1.03, fbm(p * 30.0));
        h = k; bk = 0.0024; spec = 0.02; gloss = 6.0; wrap = 0.55; rim = 0.55;
    } else if (mat == 29) {   // lips: skin with a faint moist sheen and fine vertical lines
        float lines = sin(p.x * 2400.0 + fbm(p * 90.0) * 4.0) * 0.5 + 0.5;
        albedo *= mix(0.9, 1.05, fbm(p * 90.0)) * mix(0.94, 1.02, lines); h = lines * 0.5 + fbm(p * 260.0) * 0.5;
        bk = 0.0005; spec = 0.12; gloss = 30.0; wrap = 0.45;
        sss = albedo * vec3(1.0, 0.35, 0.3);
    } else if (mat == 30) {   // brows: short dark hairs
        float st = sin(p.x * 900.0 + p.y * 300.0) * 0.5 + 0.5;
        albedo *= mix(0.6, 1.1, st); h = st; bk = 0.0005; spec = 0.08; gloss = 20.0;
    } else if (mat == 31) {   // rubber soles
        albedo *= mix(0.8, 1.05, fbm(p * 60.0)); spec = 0.05; gloss = 10.0;
    } else if (mat == 32) {   // nylon: smooth, glossy, crinkled
        float cr = fbm(p * 24.0);
        albedo *= mix(0.86, 1.06, cr); h = cr; bk = 0.0022; spec = 0.22; gloss = 30.0; rim = 0.25;
    } else if (mat == 33) {   // cotton: matte, fine weave
        vec2 d = stamp(u_dCotton, p, u_dTile[3], hs); sk = 1.3;
        albedo *= mix(0.88, 1.04, fbm(p * 40.0)) * mix(1.0, d.x, 0.8); h = fbm(p * 60.0); bk = 0.0008; spec = 0.03; gloss = 8.0; wrap = 0.35;
    } else if (mat == 34) {   // printed fabric: small flowers over the base colour
        vec3 q = p * 38.0;
        vec3 cell = floor(q);
        float rnd = hash(cell);
        vec3 jit = vec3(hash(cell + 7.1), hash(cell + 3.3), hash(cell + 11.9)) - 0.5;   // scattered, not a grid
        float petal = length(fract(q) - 0.5 - jit * 0.55);
        float flower = 1.0 - smoothstep(0.12, 0.2, petal);
        albedo = mix(albedo, mix(lin(vec3(0.62, 0.52, 0.28)), lin(vec3(0.55, 0.18, 0.2)), step(0.5, rnd)), flower * step(0.35, rnd));
        h = fbm(p * 50.0); bk = 0.001; spec = 0.03; gloss = 8.0; wrap = 0.35;
    } else if (mat == 35) {   // locs: ropes of matted hair, palm-rolled (p: around 0..1, metres along, seed; vAux: 0 root .. 1 tip)
        // The hair winds round the rope as it was rolled (a turn every 6 cm or so): locks of it as
        // streaks along that winding, single hairs finer still, and lumps where it budded. Detail
        // finer than a pixel fades to its average rather than shimmer.
        // Hair sheen runs across the strand (Kajiya-Kay): find the strand's direction from how the
        // "along" coordinate changes over the surface.
        vec3 dpx = dFdx(vWorld), dpy = dFdy(vWorld), r1 = cross(dpy, N), r2 = cross(N, dpx);
        vec3 g = (dFdx(p.y) * r1 + dFdy(p.y) * r2) * sign(dot(dpx, r1));
        if (dot(g, g) > 1e-20) { strand = normalize(g); aniso = 0.06; }
        float ang = 6.2832 * p.x;
        vec2 rnd = vec2(cos(ang), sin(ang));
        if (u_rope == 1) {   // his own hair, laid strand by strand (tools/art/locs.py): the tile wound round the rope
            vec2 uv = vec2(p.x, p.y / 0.096 + p.z * 0.37);
            float ndv = abs(dot(N, V));
            vec4 c = texture(u_tColor, uv);
            float aa = clamp(1.7 - fwidth(p.y) * 700.0, 0.0, 1.0);
            // A fuzzy outline: the rope is drawn a little fat and its edge frayed, so only the hairs that
            // stand highest reach it (more at the new growth by the scalp and at the worn tip).
            // (Drawn a quarter fatter than the rope. Its body fills the middle; toward the outline only the
            // hairs that stand highest are left, fewer and fewer: soft against the light, never fluffy.)
            float body = smoothstep(0.66, 0.5, ndv);
            if (c.a < body * mix(0.46, 0.72 + 0.26 * smoothstep(0.5, 0.12, ndv), aa) + 0.06 * smoothstep(0.96, 1.0, vAux) * aa - 0.03) discard;
            vec3 n = texture(u_tFacing, uv).rgb * 2.0 - 1.0, turnto = cross(strand, N);
            N = normalize(turnto * n.x + strand * n.y + N * max(n.z, 0.2));
            albedo *= c.rgb * 2.2 * mix(0.12, 1.0, smoothstep(0.42, 0.95, ndv));   // (between one rope and the next it is dark)
            vAoRope = mix(0.22, 1.0, texture(u_tSurface, uv).r);   // dark in the valleys of the winding, where the light doesn't get
            spec = 0.06; gloss = 20.0; wrap = 0.25; rim = 0.12; aniso = 0.42 * c.a * c.a;   // healthy hair: black, with a sheen that runs round each rope
        } else {
        float wander = fbm(vec3(rnd * 0.9, p.y * 38.0 + p.z));          // no two turns of the winding alike
        float tw = ang + p.y * (70.0 + 50.0 * fract(p.z * 0.37)) + wander * 5.0;
        float aa = clamp(1.6 - fwidth(p.y) * 900.0, 0.0, 1.0);
        vec2 hel = vec2(cos(tw), sin(tw));
        float lock = noise(vec3(hel * 4.5, p.y * 48.0 + p.z));
        float hair = noise(vec3(hel * 13.0, p.y * 230.0 + p.z * 3.0));
        float knots = fbm(vec3(rnd * 1.6, p.y * 95.0 + p.z));
        float crease = pow(ridge(vec3(rnd * 0.7, p.y * 120.0 + p.z * 2.0 + wander * 2.0)), 3.0);   // where it was pinched as it was rolled
        float fibre = mix(0.5, lock * 0.5 + hair * 0.5, aa);
        // A fuzzy outline: the rope is drawn a little fat and its edge frayed into loose hairs (more
        // of them at the new growth by the scalp and at the worn tip).
        float ndv = abs(dot(N, V));
        float edge = 1.0 - smoothstep(0.1, 0.74, ndv);
        float loose = mix(0.5, noise(vec3(hel * 16.0, p.y * 520.0 + p.z * 5.0)), aa);
        float frizz = 0.12 * (smoothstep(0.25, 0.0, vAux) + smoothstep(0.85, 1.0, vAux));
        if (loose < edge * 1.3 - 0.16 + frizz * (1.0 - edge) * 2.0 * aa) discard;
        albedo *= mix(0.62, 1.2, fibre) * mix(0.7, 1.2, knots) * (1.0 - 0.35 * crease);
        albedo *= mix(0.62, 1.0, ndv);    // hairs seen end-on between the fibres: the sides of each rope sink into shadow
        h = fibre * 0.45 + knots * 0.4 - crease * 0.35; bk = 0.0022 * aa + 0.0006; spec = 0.025; gloss = 9.0; wrap = 0.5; rim = 0.1;
        }
    } else if (mat == 37) {   // soaked long hair: many fine hairs stuck together, dark and glossy (p: across, along, seed)
        float aa = clamp(1.4 - fwidth(p.x * 60.0) * 1.2, 0.0, 1.0);
        float fine = mix(0.5, noise(vec3(fract(p.x) * 60.0, p.y * 4.0, p.z * 3.0)), aa);   // the hairs within a clump
        albedo *= mix(0.62, 1.15, fine) * mix(0.85, 1.1, fbm(vec3(p.z * 2.0, p.y * 30.0, 0.5)));
        h = fine; bk = 0.0006; spec = 0.12; gloss = 40.0; wrap = 0.25; rim = 0.08;
        vec3 dpx = dFdx(vWorld), dpy = dFdy(vWorld), r1 = cross(dpy, N), r2 = cross(N, dpx);
        vec3 g = (dFdx(p.y) * r1 + dFdy(p.y) * r2) * sign(dot(dpx, r1));
        if (dot(g, g) > 1e-20) { strand = normalize(g); aniso = 0.25; }
    } else if (mat == 25) {   // brushed stainless steel: fine streaks along the part; mostly it mirrors the room
        float aab = clamp(1.5 - length(fwidth(p)) * 2600.0, 0.0, 1.0);
        float br = mix(0.5, fbm(vec3(p.x * 2600.0, p.y * 14.0, p.z * 2600.0)), aab);
        vec2 d = stamp(u_dMetal, p, u_dTile[5], hs); sk = 1.2;
        // Carried, not boxed: scratches across the brushing, handled patches gone dull, the edges
        // polished brighter than the flats.
        albedo *= mix(0.085, 0.13, br) * mix(0.82, 1.2, d.x) * mix(1.0, 0.86, d.y * (1.0 - edge));
        h = br; bk = 0.00012; spec = 0.55 + 0.6 * edge; gloss = mix(60.0, 30.0, d.y) + 45.0 * edge; wrap = 0.1; rim = 0.3;
        metal = 0.42 * mix(1.0, 0.8, d.y) + 0.3 * edge;
        // Brushing is thousands of fine grooves along the part: light smears into a band across
        // them, which is what tells brushed steel from grey paint (the hair's sheen, on metal).
        vec3 dpx = dFdx(vWorld), dpy = dFdy(vWorld), r1 = cross(dpy, N), r2 = cross(N, dpx);
        vec3 gy = (dFdx(p.y) * r1 + dFdy(p.y) * r2) * sign(dot(dpx, r1));
        if (dot(gy, gy) > 1e-20) { strand = normalize(gy); aniso = 0.09; }
    } else if (mat == 26) {   // checkered grips: two sets of grooves crossing at 60 degrees leave rows of small diamonds
        // (in the panel's own plane, whichever way it faces; finer than a pixel it fades to its average)
        vec3 w3 = abs(normalize(vRestN));
        vec2 q = w3.x > max(w3.y, w3.z) ? p.yz : (w3.y > w3.z ? p.xz : p.xy);
        float aa = clamp(1.5 - length(fwidth(q)) * 1100.0, 0.0, 1.0);
        vec2 g = vec2(dot(q, vec2(0.866, 0.5)), dot(q, vec2(0.866, -0.5))) / 0.0013;
        vec2 t = 1.0 - abs(fract(g) * 2.0 - 1.0);                // 0 in a groove, 1 on a ridge
        float k = mix(0.45, min(t.x, t.y), aa);                  // the diamonds' points
        albedo *= mix(0.6, 1.25, k) * mix(0.93, 1.04, fbm(p * 240.0)); h = k; bk = 0.0007 * aa;
        spec = 0.06 + 0.2 * k * k; gloss = mix(14.0, 40.0, k); wrap = 0.2; rim = 0.15;   // the points wear shiny
    } else if (mat == 41) {   // gun furniture: black synthetic, faintly stippled
        vec2 d = stamp(u_dMetal, p, u_dTile[5], hs); sk = 0.6;   // (plastic scratches too, and shines where it's handled)
        albedo *= mix(0.85, 1.05, fbm(p * 400.0)) * mix(0.96, 1.12, d.x * d.y + edge * 0.5); h = fbm(p * 900.0); bk = 0.0003;
        spec = 0.12 + 0.14 * max(edge, d.y * 0.6); gloss = mix(18.0, 40.0, max(edge, d.y * 0.6)); wrap = 0.15; rim = 0.2;
    } else if (mat == 42) {   // card and paper: matte and fibrous, scuffed pale where its edges and corners have rubbed
        float fib = fbm(vec3(p.x * 700.0, p.y * 90.0, p.z * 700.0));
        albedo *= mix(0.9, 1.05, fib) * mix(0.86, 1.06, fbm(p * 22.0));
        albedo = mix(albedo, vec3(0.42, 0.39, 0.33), edge * 0.45 * smoothstep(0.35, 0.65, fbm(p * 60.0)));
        h = fib; bk = 0.00025; spec = 0.03; gloss = 8.0; wrap = 0.3; rim = 0.1;
    } else if (mat == 40) {   // blood: dark red and wet, thicker (darker) where it pools
        albedo *= mix(0.75, 1.1, fbm(p * 90.0)); h = fbm(p * 60.0) * 0.3; bk = 0.0004; spec = 0.6; gloss = 90.0; wrap = 0.3;
        sss = vec3(0.08, 0.0, 0.0);
    } else if (mat == 43) {   // blood on a floor: thin at its ragged rim, thick in its middle; the rain washes the rim out
        float grain = fbm(vec3(vWorld.x * 5.0, 1.0, vWorld.z * 5.0)), rain = clamp(u_wet, 0.0, 1.0);
        thick = clamp(vAux * 2.6 * smoothstep(0.18, 0.62, grain + vAux * 0.35), 0.0, 1.0);
        cover = smoothstep(0.0, mix(0.18, 0.7, rain), thick);
        albedo = lin(vColor.rgb) * (u_physical == 1 ? 0.3 : 1.0);   // (the lamps that find people in the dark would make paint of it)
        spec = mix(0.5, 0.12, rain); gloss = 110.0; wrap = 0.3;   // (a wet street's own shine is in the painting)
    } else if (mat == 39) {   // oiled walnut: a scan of walnut veneer laid along the part
        // The gun's length runs along y here, so the grain does too: the veneer is stamped from
        // the sides and from above with its grain along y (the plain three-way stamp would run it
        // across the stock on two of its faces). A darker figure drifts through it; the oil finish
        // is a soft satin, duller in the open pores of the dark lines.
        float t = u_dTile[4] * 0.42;   // (the scan is a metre of veneer: brought down to a stock's scale)
        vec4 sa = textureGrad(u_dWalnut, p.yz / t, gQx.yz / t, gQy.yz / t), sb = textureGrad(u_dWalnut, p.yx / t, gQx.yx / t, gQy.yx / t);
        float top = gW.z / max(gW.x + gW.z, 1e-3);
        vec4 m = mix(sa, sb, top);
        hs += mix(stampSlope(sa, gQx.yz, gQy.yz), stampSlope(sb, gQx.yx, gQy.yx), top); sk = 1.0;
        float g = clamp(m.b * 2.0, 0.0, 2.0);
        float fig = fbm(vec3(p.x * 28.0, p.y * 5.0, p.z * 28.0));
        albedo *= clamp(pow(g, 4.0), 0.35, 1.9) * mix(0.55, 1.2, fig) * mix(0.94, 1.03, fbm(p * 90.0));
        albedo = mix(albedo, albedo * vec3(1.25, 1.05, 0.8), edge * 0.5);   // rubbed pale along its edges
        h = fbm(p * 160.0); bk = 0.0002; spec = mix(0.07, 0.2, m.a) + 0.06 * edge; gloss = mix(18.0, 46.0, m.a); wrap = 0.3;
    } else if (mat == 38) {   // a drop of water: dark and glassy, it shows only where it catches the light
        spec = 1.4; gloss = 320.0; wrap = 0.0; rim = 0.5;
    } else if (mat == 44) {   // window glass: flat, so a lamp shows in it as a small spot and never fills the pane
        spec = 0.05; gloss = 4000.0; wrap = 0.0; rim = 0.5;
    } else if (mat == 24) {   // raw dermis where the outer skin slipped off: wet and pink
        albedo *= mix(0.7, 1.1, fbm(p * 55.0)); h = fbm(p * 140.0); bk = 0.0008; spec = 0.35; gloss = 50.0; wrap = 0.5;
        sss = vec3(0.09, 0.04, 0.035);
    }
    // Soaked cloth (a garment's vAux: how wet): darker, and a dull sheen where the water sits.
    bool cloth = mat == 3 || mat == 4 || mat == 5 || mat == 6 || mat == 27 || mat == 28 || mat == 32 || mat == 33 || mat == 34;
    float soak = cloth ? vAux : 0.0;   // how wet a garment is (its own, or at least well soaked on the Drowned)
    if (cloth && u_skin == 1 && u_drowned > 0.5) soak = max(soak, 0.65);
    if (soak > 0.0) {
        bool thick = mat == 4 || mat == 28;   // wool and knit drink the water: dark, barely shining
        albedo *= 1.0 - (thick ? 0.3 : 0.36) * soak;
        spec = mix(spec, thick ? 0.06 : 0.16, soak); gloss = mix(gloss, thick ? 14.0 : 28.0, soak); bk *= 1.0 - 0.4 * soak;
        // And what the canal left in it: silt settled in patches and thick toward the hems, dark
        // slime run down it in streaks, a green cast where weed has grown into the weave.
        float patchy = smoothstep(0.3, 0.62, fbm(p * 3.5 + 5.0)) + (1.0 - smoothstep(0.0, 0.6, up)) * 0.6;
        float streak = smoothstep(0.5, 0.9, noise(vec3(p.x * 38.0, p.y * 2.6, p.z * 38.0))) * smoothstep(0.3, 0.6, fbm(p * 2.0 + 13.0));
        albedo = mix(albedo, albedo * vec3(0.62, 0.82, 0.52), soak * 0.5 * smoothstep(0.4, 0.7, fbm(p * 2.1 + 17.0)));
        albedo = mix(albedo, lin(vec3(0.17, 0.14, 0.1)) * mix(0.6, 1.1, fbm(p * 30.0)), clamp(soak * (0.4 + 0.7 * patchy + 0.5 * streak), 0.0, 0.88));
        spec *= 1.0 - 0.7 * patchy * soak;
    }
    // The Drowned died screaming, and what came up ran down them: a bib of old blood from the chin
    // down the chest (rest pose: metres, feet at 0, the front toward -z), thick under the mouth,
    // breaking into runs lower down. On their skin and on their soaked clothes alike.
    if (mat == 2 || soak > 0.0) {
        float wob = (fbm(vec3(up * 9.0, 3.0, 1.0)) - 0.5) * 0.09;
        float down = smoothstep(0.95, 1.3, up) * (1.0 - smoothstep(1.5, 1.6, up));
        float width = mix(0.04, 0.13, smoothstep(1.52, 1.2, up));
        float runny = mix(1.0, smoothstep(0.3, 0.7, noise(vec3(vRest.x * 70.0, up * 3.0, 0.5))), smoothstep(1.38, 1.1, up));
        float bib = (1.0 - smoothstep(width * 0.45, width, abs(vRest.x + wob))) * down * runny * step(vRestN.z, 0.2)
                  * smoothstep(0.2, 0.45, fbm(p * 14.0 + 40.0) + 0.3) * float(u_skin);
        albedo = mix(albedo, lin(vec3(0.2, 0.035, 0.03)) * mix(0.5, 1.1, fbm(p * 50.0)), bib * 0.9);
        spec = mix(spec, 0.3, bib * 0.6); gloss = mix(gloss, 50.0, bib * 0.6);
    }
    // Folds: what tells cloth from rubber at any distance. Cloth hangs and bunches in creases a few
    // centimetres across: long ones down the drape, short ones across it where it gathers (elbows,
    // knees, the waist: where the baked occlusion is deep). Thin raised ridges of warped noise in the
    // garment's own space (so they move with it), darker in their valleys, and bumped a few
    // millimetres so every light picks them out. Leather folds too, broader and shallower.
    if (cloth || mat == 7) {
        bool heavy = mat == 4 || mat == 28 || mat == 7;
        float warp = fbm(p * 5.0);
        vec3 qd = vec3(p.x * 13.0, p.y * 4.2, p.z * 13.0) + warp * 2.6;          // down the drape
        vec3 qa = vec3(p.x * 5.0, p.y * 19.0, p.z * 5.0) + warp * 2.2 + 11.3;    // across it
        float gather = smoothstep(0.98, 0.55, vAo);
        float fd = ridge(qd), fa = ridge(qa);
        fd = fd * fd * (3.0 - 2.0 * fd); fa = fa * fa * (3.0 - 2.0 * fa);       // rounded ridges: cloth rolls, it doesn't crease like paper
        float fold = mix(fd * 0.55, max(fd * 0.55, fa), gather) * (heavy ? 0.6 : 1.0);
        float px = length(fwidth(p)) * 13.0;                                   // (creases finer than a pixel fade out, not shimmer)
        fold *= clamp(1.6 - px * 2.2, 0.0, 1.0);
        albedo *= 1.0 - 0.22 * (mix(0.3, 0.75, gather) - fold) * (heavy ? 0.7 : 1.0);
        N = bumpN(N, fold, heavy ? 0.005 : 0.008);
    }
    if (bk > 0.0) N = bumpN(N, h, bk);
    // (A stamp's relief fades as it shrinks under a pixel: grain too small to see must not sparkle.)
    if (sk > 0.0) N = bumpS(N, hs, sk * clamp(1.25 - (length(gQx) + length(gQy)) * 260.0, 0.2, 1.0));

    // The street on him: what a doll fresh from the box lacks. (p is the garment's own space, metres, feet at 0.)
    bool garment = cloth || mat == 7;
    float fuzz = 0.0;
    if (garment) {
        // Wear: cloth is never one colour. Faded where it rubs, darker where it is damp or dirty, in patches a hand wide.
        albedo *= mix(0.76, 1.1, fbm(p * 7.0)) * mix(0.9, 1.06, fbm(p * 2.2 + 3.1));
        // The flood's mud up the legs: thick at the hem, gone by the knee, dried paler at its edge.
        float splash = (1.0 - smoothstep(0.04, 0.46, up)) * (0.35 + 0.65 * fbm(vec3(p.x * 16.0, p.y * 7.0, p.z * 16.0)));
        albedo = mix(albedo, vec3(0.045, 0.038, 0.03), clamp(splash * 0.75, 0.0, 0.7));
        spec = mix(spec, 0.02, splash); 
        if (mat == 6) {    // denim wears pale where it bends and rubs: the thighs, the knees, the seat; dark in the seams
            float rub = smoothstep(0.3, 0.75, fbm(vec3(p.x * 9.0, p.y * 4.0, p.z * 9.0) + 4.0)) * smoothstep(0.2, 0.5, up) * (1.0 - smoothstep(0.85, 1.0, up));
            albedo = mix(albedo, albedo * 1.9 + vec3(0.012, 0.016, 0.024), rub * 0.6);
        }
        wrap *= 0.45;      // a harder edge between lit and unlit: soft wrap-round light is what makes cloth look moulded
        fuzz = mat == 7 ? 0.12 : 0.32;   // the nap of cloth catching light at grazing angles
    }
    if (mat == 35) fuzz = 0.7;   // loose hairs round each loc catch the light from behind: a soft halo
    if (mat == 31 || mat == 7) {   // boots and soles: mud
        float muck = (1.0 - smoothstep(0.0, 0.2, up)) * (0.4 + 0.6 * fbm(p * 30.0));
        albedo = mix(albedo, vec3(0.05, 0.042, 0.033), clamp(muck, 0.0, 0.8));
    }
    if (mat == 1) {   // living skin: uneven as skin is (ruddier and paler in patches), and a harder light on it
        albedo *= mix(0.88, 1.08, fbm(p * 11.0)) * mix(vec3(1.0), vec3(1.06, 0.95, 0.93), smoothstep(0.45, 0.7, fbm(p * 5.0 + 9.0)));
        // Light gets into skin and comes out a little way off, red travelling furthest: the edge of
        // every shadow on him glows warm instead of going grey (what tells flesh from painted clay).
        wrap = 0.42; bleed = vec3(1.0, 0.42, 0.28);
    }
    // Rain: whatever faces the sky is wet. Cloth darkens and takes a dull sheen, skin and hair shine,
    // and single drops catch the lamps. A little damp everywhere: the air is full of it.
    if (u_wet > 0.0) {
        float up = smoothstep(0.1, 0.75, Ng.y);
        float w = u_wet * clamp(0.22 + up * (0.55 + 0.45 * fbm(p * 9.0)), 0.0, 1.0);
        // (drops a millimetre or two across: where a pixel covers more than that, they would only
        // sparkle at random from frame to frame, the "static" of a sequinned jacket. Gone by then.)
        float dropsAA = clamp(1.6 - length(fwidth(p)) * 1400.0, 0.0, 1.0);
        float drops = pow(noise(p * 700.0), 9.0) * up * u_wet * dropsAA;
        if (garment) { albedo *= 1.0 - 0.32 * w; spec = mix(spec, 0.2, w); gloss = mix(gloss, 34.0, w); fuzz *= 1.0 - 0.6 * w; }
        else if (mat == 1 || mat == 29) { spec += 0.22 * w; gloss = mix(gloss, 60.0, w); }
        else if (baked) { albedo *= 1.0 - 0.3 * w * rough; rough = mix(rough, 0.22, w * 0.75); }
        else if (mat == 8 || mat == 35 || mat == 37) { albedo *= 1.0 - 0.25 * w; spec += 0.2 * w; gloss = mix(gloss, 50.0, w); }
        spec += drops * 1.5; gloss = mix(gloss, 180.0, clamp(drops * 3.0, 0.0, 1.0));
    }
    float ao = mix(vAo, vAo * vAo, 0.55) * vAoRope;   // deeper in the creases and under the arms than the bake alone
    // Specular anti-aliasing: where the bumped normal swings a long way between neighbouring pixels
    // (fine detail seen from the game's distance), a tight highlight would land on one pixel and not
    // the next and flicker as he moves. Widen it by how much the normal varies across the pixel
    // (after Kaplanyan's filtering), so it reads as the sheen it would be.
    vec3 dN = fwidth(N);
    float nvar = min(dot(dN, dN), 0.25);
    float soften = 1.0 / (1.0 + gloss * nvar * 2.0);
    spec *= mix(1.0, soften, 0.6); gloss *= soften; aniso *= soften;

    if (baked) { ao = occ; rough = clamp(sqrt(rough * rough + min(nvar * 1.5, 0.2)), 0.05, 1.0); }
    bool real = u_physical == 1;
    vec3 col, f0 = mix(vec3(0.04), albedo, mirror);
    if (real) {   // the room's bounce light, from every side it comes from
        col = albedo * (1.0 - mirror) * probe(N, 5.0) * ao;
        float r = baked ? rough : clamp(pow(2.0 / (gloss + 2.0), 0.25), 0.1, 1.0), nv = max(dot(N, V), 0.02);
        vec3 fr = f0 + (max(vec3(1.0 - r), f0) - f0) * pow(1.0 - nv, 5.0);
        float seen = clamp(pow(nv + ao, exp2(-16.0 * r - 1.0)) - 1.0 + ao, 0.0, 1.0);        // (reflections go dark in the creases too)
        col += probe(reflect(-V, N), r * 5.0) * fr * seen * (baked ? 1.0 : clamp(spec * 6.0, 0.15, 1.0));
    } else col = albedo * mix(u_ambBottom, u_ambTop, N.y * 0.5 + 0.5) * ao;
    vec4 reach = real && u_gridOn == 1 ? reaching(vWorld) : vec4(1.0);
    for (int i = 0; i < 8; i++) {
        if (i >= u_lightCount) break;
        vec3 L; float att = 1.0;
        int type = int(u_lightCol[i].w + 0.5);
        bool lamp = type >= 4;   // one of the painter's, at its true strength (4 point, 5 spot, 6 sun, 7 panel): it falls off with the square
        if (type == 2 || type == 6) { L = normalize(-u_lightDir[i].xyz); }
        else if (lamp) {
            vec3 d = u_lightPos[i].xyz - vWorld; float dist = length(d); L = d / max(dist, 1e-4);
            att = 1.0 / (dist * dist + 0.02);
            float c = dot(-L, normalize(u_lightDir[i].xyz + vec3(0.0, 1e-6, 0.0)));
            if (type == 5) att *= smoothstep(u_lightDir[i].w, mix(u_lightDir[i].w, 1.0, 0.25), c);
            if (type == 7) att *= max(c, 0.0);
        }
        else {
            vec3 d = u_lightPos[i].xyz - vWorld; float dist = length(d); L = d / max(dist, 1e-4);
            float x = clamp(1.0 - pow(dist / u_lightPos[i].w, 4.0), 0.0, 1.0);
            att = x * x / (1.0 + dist * dist * 0.35);
            if (type == 1) att *= smoothstep(u_lightDir[i].w, mix(u_lightDir[i].w, 1.0, 0.3), dot(-L, normalize(u_lightDir[i].xyz)));
        }
        if (lamp && i < 4) att *= reach[i];
        vec3 lc = u_lightCol[i].rgb * att;
        // Shadow lookups pushed out along the surface and, the more it turns away from the light,
        // toward the light: a body lying in a lamp's grazing light otherwise shadows itself in stripes.
        float graze = 1.0 - clamp(dot(Ng, L), 0.0, 1.0);
        vec3 Ps = vWorld + Ng * (baked ? 0.022 : 0.012) + L * (0.004 + 0.03 * graze);
        if (i == u_shadowLight[0]) lc *= 0.06 + 0.94 * shadowIn(texture1, u_shadowVP[0], Ps);
        else if (i == u_shadowLight[1]) lc *= 0.06 + 0.94 * shadowIn(texture2, u_shadowVP[1], Ps);
        float ndl = dot(N, L);
        if (baked) {
            // Skin lets light in: it creeps past the shadow's edge, red furthest. Cloth and wood don't.
            vec3 creep = flesh * vec3(0.5, 0.22, 0.14);
            col += albedo * (1.0 - mirror) * max((ndl + creep) / (1.0 + creep), 0.0) * lc * mix(ao, 1.0, 0.3);
            if (ndl > 0.0) {   // GGX, as Cycles has it
                vec3 Hv = normalize(L + V);
                float a2 = rough * rough * rough * rough, nh = max(dot(N, Hv), 0.0), nv = max(dot(N, V), 0.03), vh = max(dot(V, Hv), 0.0);
                float dd = nh * nh * (a2 - 1.0) + 1.0, k = (rough + 1.0) * (rough + 1.0) / 8.0;
                float g = 0.25 / ((ndl * (1.0 - k) + k) * (nv * (1.0 - k) + k));
                col += (f0 + (1.0 - f0) * pow(1.0 - vh, 5.0)) * min(a2 / (dd * dd) * g, 40.0) * ndl * lc * ao;   // (lc is irradiance over pi)
            }
            continue;
        }
        vec3 wr = wrap * bleed;
        col += albedo * max((ndl + wr) / (1.0 + wr), 0.0) * lc * ao;
        col += sss * (0.5 - 0.5 * ndl) * lc * 0.35;                                  // light bleeding through flesh
        if (fuzz > 0.0) col += fuzz * albedo * pow(1.0 - max(dot(N, V), 0.0), 3.0) * max(ndl * 0.5 + 0.5, 0.0) * lc * ao;   // cloth's nap
        col += spec * pow(max(dot(N, normalize(L + V)), 0.0), gloss) * lc * step(0.0, ndl) * ao;
        if (metal > 0.0 && u_softbox > 0.0)   // the softbox itself, mirrored: a broad patch with soft edges
            col += metal * u_softbox * smoothstep(0.72, 0.93, dot(reflect(-V, N), L)) * lc * ao;
        if (aniso > 0.0) {   // a band of sheen across hair, tinted by the hair's own colour
            float th = dot(strand, normalize(L + V));
            col += aniso * pow(sqrt(max(1.0 - th * th, 0.0)), 48.0) * lc * step(0.0, ndl) * ao * (vec3(0.2) + albedo * 4.0);
        }
    }
    col += albedo * u_fill * (0.35 + 0.65 * max(dot(N, V), 0.0)) * ao;   // the fill, from the camera's side
    if (metal > 0.0 && !real) {   // bare metal mirrors its surroundings, tinted by its own colour (strongest at grazing angles)
        vec3 R = reflect(-V, N);
        vec3 env = mix(u_envBottom, u_envTop, smoothstep(-0.15, 0.55, R.y));
        float fres = mix(1.0, 1.5, pow(1.0 - max(dot(N, V), 0.0), 5.0));
        vec3 tint = mix(vec3(1.0), albedo / max(max(albedo.r, max(albedo.g, albedo.b)), 0.02), 0.25);
        col += env * metal * fres * tint * ao;
    }
    if (real) {
        if (metal > 0.0) col += probe(reflect(-V, N), 1.5) * metal * ao;
        if (u_mistOn == 1) {
            vec4 c = u_mistVP * vec4(vWorld, 1.0);
            vec4 m = texture(u_mist, vec2(0.5, 0.5) + vec2(0.5, -0.5) * c.xy / max(c.w, 0.01));
            float s = min(c.w / max(m.a * u_mistReach, 0.1), 1.0);
            col += m.rgb * m.rgb * u_probeGain * s * s * s;   // (what glows is the air by the lamp, at the far end: half way there has little of it)
        }
        finalColor = vec4(agx(col), 1.0);
        if (mat == 43) { finalColor = vec4(finalColor.rgb * cover, 0.0); lets = vec4(exp(-cover * (0.35 + 1.3 * thick) * vec3(0.9, 4.0, 4.2)), 1.0); }
        return;
    }
    col += pow(1.0 - max(dot(N, V), 0.0), 4.0) * rim * u_rim * ao;
    col = mix(col, u_fog, fogf * 0.6);
    finalColor = vec4(pow(filmic(max(col, 0.0)), vec3(1.0 / 2.2)), 1.0);
    if (mat == 43) { finalColor = vec4(finalColor.rgb * cover, 0.0); lets = vec4(exp(-cover * (0.35 + 1.3 * thick) * vec3(0.9, 4.0, 4.2)), 1.0); }
})";

// What the painting puts in front of the people on their canvas (game_people.cpp): its depth alone. The samples of one
// pixel are spread over the plate's own pixel, so an edge he walks behind is as soft as the painting's.
const char* FRONT_FS = R"(#version 330
in vec2 fragTexCoord;
uniform sampler2D texture0; uniform float u_near; uniform float u_far; uniform float u_depthMax;
uniform int u_fold; uniform ivec2 u_from; uniform vec2 u_pixel;   // samples across a pixel; the tile's corner; a pixel, in the plate's uv
out vec4 finalColor;
void main() {
    vec2 s = (vec2((ivec2(gl_FragCoord.xy) - u_from) % u_fold) + 0.5) / float(u_fold) - 0.5;
    vec2 uv = fragTexCoord + vec2(s.x, -s.y) * max(1.0 / vec2(textureSize(texture0, 0)) - u_pixel, vec2(0.0));
    vec2 rg = texture(texture0, uv).rg;
    float d = max((floor(rg.r * 255.0 + 0.5) * 256.0 + floor(rg.g * 255.0 + 0.5)) / 65535.0 * u_depthMax, 0.01);     // (nearer than the tile begins: in front of all of it)
    gl_FragDepth = clamp(((u_far + u_near) / (u_far - u_near) - (2.0 * u_far * u_near) / ((u_far - u_near) * d)) * 0.5 + 0.5, 0.0, 1.0);
    finalColor = vec4(0.0);
}
)";

// Their canvas averaged down over the picture: u_fold x u_fold samples a pixel, and the nearest one's depth.
const char* PEOPLE_FS = R"(#version 330
in vec2 fragTexCoord;
uniform sampler2D texture0; uniform sampler2D u_deep;
uniform int u_fold; uniform ivec2 u_from; uniform ivec2 u_at;     // samples across a pixel; the tile's corner there, and here
uniform vec2 u_range; uniform vec2 u_room;                        // near and far: the tile's, and the room's
out vec4 finalColor;
void main() {
    ivec2 p = u_from + (ivec2(gl_FragCoord.xy) - u_at) * u_fold;
    vec4 sum = vec4(0.0);
    float near = 1.0;
    for (int j = 0; j < u_fold; ++j)
        for (int i = 0; i < u_fold; ++i) {
            vec4 c = texelFetch(texture0, p + ivec2(i, j), 0);
            sum += c;
            if (c.a > 0.0) near = min(near, texelFetch(u_deep, p + ivec2(i, j), 0).r);
        }
    if (sum.a <= 0.0) discard;
    float d = 2.0 * u_range.x * u_range.y / (u_range.y + u_range.x - (near * 2.0 - 1.0) * (u_range.y - u_range.x));   // (m)
    gl_FragDepth = ((u_room.y + u_room.x) / (u_room.y - u_room.x) - (2.0 * u_room.y * u_room.x) / ((u_room.y - u_room.x) * d)) * 0.5 + 0.5;
    finalColor = sum / float(u_fold * u_fold);
}
)";

// The plate also RECEIVES the characters' shadows: each pixel's painted depth gives its position in
// the room, which is looked up in the lights' shadow maps (the room itself was lit in Cycles, so
// only the characters are in those maps). Shadowed pixels lose that light's share of brightness.
const char* PLATE_FS = R"(#version 330
in vec2 fragTexCoord;
uniform sampler2D texture0; uniform sampler2D u_depth;
uniform float u_near; uniform float u_far; uniform float u_depthMax;
uniform mat4 u_invView; uniform vec2 u_tanHalf;          // the camera: pixel + depth -> room position
uniform sampler2D u_shadow0; uniform sampler2D u_shadow1;
uniform mat4 u_shadowVP[2]; uniform vec4 u_shadowL[2];   // light position (xyz) and shadow strength (w, 0 = off)
// Lights the painting never saw (a muzzle flash, a flashlight): position + range, colour + kind
// (w: 0 point, 1 spot), spot direction + cos(half angle). Black = off.
uniform vec4 u_dynPos[2]; uniform vec4 u_dynCol[2]; uniform vec4 u_dynDir[2];
uniform int u_dynShadow[2];   // which shadow map holds each of those lights' shadows (-1: none)
// The street's live lights (dw/fxlive.hpp): each the difference from the light the painting was
// rendered with, round its spot (position + reach; colour, + brighter, - darker). Reach 0: off.
uniform vec4 u_fxPos[4]; uniform vec4 u_fxCol[4];
out vec4 finalColor;
float decode(vec2 rg) { return (floor(rg.r * 255.0 + 0.5) * 256.0 + floor(rg.g * 255.0 + 0.5)) / 65535.0; }
// How much of a light at `lp` a character hides from the point P (0..1, softened over 3x3 texels).
float occluded(sampler2D sm, mat4 vp, vec3 lp, vec3 P) {
    vec3 toL = normalize(lp - P);
    vec4 q = vp * vec4(P + toL * 0.03, 1.0);                // nudged toward the light: floors don't shadow themselves
    if (q.w <= 0.0) return 0.0;
    vec3 c = q.xyz / q.w * 0.5 + 0.5;
    if (c.x <= 0.0 || c.x >= 1.0 || c.y <= 0.0 || c.y >= 1.0 || c.z >= 1.0) return 0.0;
    vec2 t = 1.6 / vec2(textureSize(sm, 0));
    float hidden = 0.0;
    for (int x = -1; x <= 1; x++)
        for (int y = -1; y <= 1; y++) hidden += 1.0 - step(c.z - 0.0015, texture(sm, c.xy + vec2(x, y) * t).r);
    return hidden / 9.0;
}
// A painted lamp's shadow: how much darker the painting gets (it was lit by that lamp).
float castShadow(sampler2D sm, mat4 vp, vec4 L, vec3 P, vec3 N) {
    vec3 toL = L.xyz - P;
    float dist = length(toL);
    float facing = clamp(dot(N, toL / dist) * 1.6, 0.0, 1.0);   // how squarely this surface faces the light (its far side was never lit by it)
    return occluded(sm, vp, L.xyz, P) * facing * min(1.0, 2.2 * L.w / (1.0 + dist * dist * 0.35));
}
// Where the painting's surface is, at a spot in it (world).
vec3 at(vec2 uv, float d) {
    vec2 ndc = vec2(uv.x * 2.0 - 1.0, 1.0 - uv.y * 2.0);
    return (u_invView * vec4(ndc.x * d * u_tanHalf.x, ndc.y * d * u_tanHalf.y, -d, 1.0)).xyz;
}
float deep(vec2 uv) { return max(decode(texture(u_depth, uv).rg) * u_depthMax, u_near * 1.01); }
// One step along the painted surface from P: the side that stays on it (the nearer in depth), measured
// over two of the depth plate's own pixels. (Measured over the screen's, which are finer than the
// plate's, neighbouring pixels disagreed about which way a flat floor faces: stripes in every shadow.)
vec3 along(vec2 uv, vec2 step_, float d, vec3 P) {
    float a = deep(uv + step_), b = deep(uv - step_);
    return abs(a - d) < abs(b - d) ? at(uv + step_, a) - P : P - at(uv - step_, b);
}
void main() {
    vec3 col = texture(texture0, fragTexCoord).rgb;
    float d = deep(fragTexCoord);
    float zn = (u_far + u_near) / (u_far - u_near) - (2.0 * u_far * u_near) / ((u_far - u_near) * d);
    gl_FragDepth = zn * 0.5 + 0.5;
    vec3 P = at(fragTexCoord, d);
    vec2 px = 1.0 / vec2(textureSize(u_depth, 0)), mid = (floor(fragTexCoord / px) + 0.5) * px;   // (from the plate's pixel's own middle)
    vec3 Pm = at(mid, d);
    vec3 N = normalize(cross(along(mid, vec2(2.0 * px.x, 0.0), d, Pm), along(mid, vec2(0.0, -2.0 * px.y), d, Pm)) + vec3(0.0, 1e-9, 0.0));
    vec3 cam = (u_invView * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
    vec3 Nf = dot(N, cam - P) < 0.0 ? -N : N;
    float dark = 0.0;
    if (u_shadowL[0].w > 0.0) dark += castShadow(u_shadow0, u_shadowVP[0], u_shadowL[0], P, Nf);
    if (u_shadowL[1].w > 0.0) dark += castShadow(u_shadow1, u_shadowVP[1], u_shadowL[1], P, Nf);
    // Relight the painting: the plate's own colour stands in for the surface's (it's already lit, so
    // give the dark corners a floor), turned toward the new light by the normal rebuilt from depth.
    vec3 alb = max(col, vec3(0.07)) * 1.5, add = vec3(0.0);
    for (int i = 0; i < 2; i++) {
        if (dot(u_dynCol[i].rgb, vec3(1.0)) <= 0.0) continue;
        vec3 toL = u_dynPos[i].xyz - P;
        float dist = length(toL);
        vec3 L = toL / max(dist, 1e-4);
        float x = clamp(1.0 - pow(dist / u_dynPos[i].w, 4.0), 0.0, 1.0);
        float att = x * x / (1.0 + dist * dist * 0.9);
        if (u_dynCol[i].w > 0.5) att *= smoothstep(u_dynDir[i].w, mix(u_dynDir[i].w, 1.0, 0.35), dot(-L, normalize(u_dynDir[i].xyz)));
        // Where a Drowned stands in the way, this light never arrives: its shadow on the painting.
        if (u_dynShadow[i] == 0) att *= 1.0 - occluded(u_shadow0, u_shadowVP[0], u_dynPos[i].xyz, P);
        else if (u_dynShadow[i] == 1) att *= 1.0 - occluded(u_shadow1, u_shadowVP[1], u_dynPos[i].xyz, P);
        add += alb * u_dynCol[i].rgb * att * max(dot(Nf, L), 0.0);
    }
    vec3 live = vec3(0.0);
    for (int i = 0; i < 4; i++) {
        if (u_fxPos[i].w <= 0.0) continue;
        vec3 toL = u_fxPos[i].xyz - P;
        float dist = length(toL);
        float x = clamp(1.0 - dist / u_fxPos[i].w, 0.0, 1.0);
        live += u_fxCol[i].rgb * x * x * (0.35 + 0.65 * max(dot(Nf, toL / max(dist, 1e-4)), 0.0));
    }
    finalColor = vec4(col * (1.0 - clamp(dark, 0.0, 0.82)) * (vec3(1.0) + min(live, vec3(0.0))) + add + alb * max(live, vec3(0.0)) * 0.5, 1.0);
})";

// The live layer's sprites (dw/fxlive.hpp; game_fx.cpp draws them on quads that face the camera,
// upright, depth-tested against the painting). Shared noise:
#define DW_FX_NOISE \
    "float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7)) + u_seed * 13.7) * 43758.5453); }\n" \
    "float vnoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);\n" \
    "  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y); }\n" \
    "float fbm(vec2 p) { float v = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { v += a * vnoise(p); p *= 2.03; a *= 0.5; } return v; }\n"

// Flames: a tongue narrowing as it rises, the air round it churning (domain-warped noise), its top
// torn into licks and wisps, deep red at its edges to yellow-white at its heart, embers carried up
// out of it and winking out (added to the picture: light, not paint).
const char* FIRE_FS = "#version 330\n"
    "in vec2 fragTexCoord; out vec4 finalColor;\n"
    "uniform float u_time; uniform float u_seed; uniform float u_power;\n"
    DW_FX_NOISE
    R"(void main() {
    float y = 1.0 - fragTexCoord.y, x = (fragTexCoord.x - 0.5) * 2.0, t = u_time;
    vec2 p = vec2(x * 2.6, y * 3.2 - t * 2.6);
    vec2 q = vec2(fbm(p + vec2(0.0, t * 0.4)), fbm(p + vec2(5.2, 1.3) - vec2(0.0, t * 0.3)));
    float n = fbm(p + 1.8 * q);
    float lick = fbm(vec2(x * 6.0, y * 2.2 - t * 4.2) + 3.1 * q);
    float width = (1.0 - y) * 0.9 + 0.06;
    float body = 1.0 - smoothstep(width * 0.45, width, abs(x) + (n - 0.5) * 0.75);
    body *= 1.0 - smoothstep(0.35, 0.95, y + (lick - 0.5) * 0.9 * y);
    float heat = clamp(body * (1.25 - y * 1.25) + (n - 0.45) * 0.7 * body, 0.0, 1.0);
    vec3 c = mix(vec3(0.45, 0.04, 0.0), vec3(0.95, 0.32, 0.03), smoothstep(0.08, 0.45, heat));
    c = mix(c, vec3(1.0, 0.72, 0.25), smoothstep(0.45, 0.8, heat));
    c = mix(c, vec3(1.0, 0.95, 0.8), smoothstep(0.85, 1.0, heat));
    float a = smoothstep(0.03, 0.3, heat) * smoothstep(0.0, 0.06, y) * u_power;
    vec2 g = vec2(x * 7.0, y * 9.0 - t * 3.0), cell = floor(g), f = fract(g) - 0.5;
    vec2 off = (vec2(hash(cell + 3.0), hash(cell + 9.0)) - 0.5) * 0.5;
    float ember = step(0.93, hash(cell + 17.0)) * smoothstep(0.12, 0.0, length(f + off))
                * smoothstep(1.0, 0.45, y) * smoothstep(0.25, 0.5, y) * step(0.5, fract(hash(cell + 5.0) + t * 0.7));
    c += vec3(1.0, 0.6, 0.2) * ember * 2.0;
    finalColor = vec4(c * 1.5, max(a, ember * u_power));
})";

// Smoke: billows rising and spreading, dark, lit orange from below by what's burning.
const char* SMOKE_FS = "#version 330\n"
    "in vec2 fragTexCoord; out vec4 finalColor;\n"
    "uniform float u_time; uniform float u_seed; uniform float u_power;\n"
    DW_FX_NOISE
    R"(void main() {
    float y = 1.0 - fragTexCoord.y, x = (fragTexCoord.x - 0.5) * 2.0;
    float n = fbm(vec2(x * 2.4, y * 3.0 - u_time * 0.55) + vec2(u_time * 0.06, 0.0));
    float spread = 0.3 + y * 0.7;
    float puff = (1.0 - smoothstep(spread * 0.35, spread, abs(x) + (n - 0.5) * 0.6)) * smoothstep(0.0, 0.2, y) * (1.0 - smoothstep(0.6, 1.0, y));
    float a = clamp(puff * (n * 1.4 - 0.2), 0.0, 1.0) * 0.6 * u_power;
    vec3 c = mix(vec3(0.3, 0.13, 0.05), vec3(0.055, 0.055, 0.06), smoothstep(0.0, 0.3, y));
    finalColor = vec4(c, a);
})";

// A filmed fire (tools/art/vuur.py; dw/film.hpp): one sheet holds the flames, one the firelight in the smoke and how much the
// smoke hides, each as its square root; here they take their colours. The same mix as vuur.py's colour(): change both.
const char* VUUR_VS = R"(#version 330
in vec3 vertexPosition; uniform mat4 mvp; out vec3 vAt;
void main() { vAt = vertexPosition; gl_Position = mvp * vec4(vertexPosition, 1.0); })";
const char* VUUR_FS = R"(#version 330
in vec3 vAt; out vec4 finalColor;
uniform sampler2D texture0, u_smoke; uniform mat4 u_plateVP; uniform vec4 u_rectF, u_rectS; uniform vec2 u_cellsF, u_cellsS;
uniform vec3 u_now, u_next; uniform float u_mix, u_power;      // two frames and how far between them, twice
vec2 cell(sampler2D s, vec2 cells, float n, vec2 q) {
    vec2 c = vec2(mod(n, cells.x), floor(n / cells.x)), size = 1.0 / cells, half_px = 0.5 / vec2(textureSize(s, 0));
    vec2 m = texture(s, clamp((c + q) * size, c * size + half_px, (c + 1.0) * size - half_px)).ra;
    return m * m;
}
vec2 seen(sampler2D s, vec4 rect, vec2 cells, vec2 uv) {
    vec2 q = (uv - rect.xy) / (rect.zw - rect.xy);
    if (any(lessThan(q, vec2(0.0))) || any(greaterThan(q, vec2(1.0)))) return vec2(0.0);
    vec2 m = mix(cell(s, cells, u_now.x, q), cell(s, cells, u_now.y, q), u_now.z);
    if (u_mix > 0.0) m = mix(m, mix(cell(s, cells, u_next.x, q), cell(s, cells, u_next.y, q), u_next.z), u_mix);
    return m * u_power;
}
void main() {
    vec4 p = u_plateVP * vec4(vAt, 1.0);
    if (p.w <= 0.0) discard;
    vec2 uv = vec2(0.5, 0.5) + vec2(0.5, -0.5) * p.xy / p.w, k = seen(u_smoke, u_rectS, u_cellsS, uv);
    float e = seen(texture0, u_rectF, u_cellsF, uv).x, s = k.x, a = k.y;
    if (e + s + a < 0.002) discard;
    vec3 c = mix(vec3(0.0), vec3(0.36, 0.055, 0.008), smoothstep(0.0, 0.17, e));
    c = mix(c, vec3(0.86, 0.29, 0.035), smoothstep(0.12, 0.40, e));
    c = mix(c, vec3(1.0, 0.62, 0.19), smoothstep(0.36, 0.66, e));
    c = mix(c, vec3(1.0, 0.91, 0.66), smoothstep(0.62, 0.92, e));
    vec3 smoke = vec3(0.052, 0.047, 0.050) * a + vec3(0.78, 0.30, 0.085) * pow(s, 1.25);
    float clear = (1.0 - a) * (1.0 - 0.85 * smoothstep(0.05, 0.6, e));
    finalColor = vec4(c + smoke * (1.0 - 0.8 * smoothstep(0.1, 0.6, e)), 1.0 - clear);
})";

// A glow: a lamp's halo (a beacon at its flash, the arc where a wire touches the road).
const char* GLOW_FS = R"(#version 330
in vec2 fragTexCoord; out vec4 finalColor;
uniform vec3 u_color; uniform float u_power;
void main() {
    float d = distance(fragTexCoord, vec2(0.5)) * 2.0;
    float a = (exp(-d * d * 7.0) + exp(-d * 22.0) * 0.8) * u_power;
    finalColor = vec4(u_color * 1.4, a);
})";

const char* BLOB_FS = R"(#version 330
in vec2 fragTexCoord; out vec4 finalColor; uniform float u_strength;
void main() {
    float d = distance(fragTexCoord, vec2(0.5)) * 2.0;
    finalColor = vec4(0.0, 0.0, 0.0, (1.0 - smoothstep(0.25, 1.0, d)) * u_strength);
})";

const char* POST_FS = R"(#version 330
in vec2 fragTexCoord; uniform sampler2D texture0; uniform float u_time; uniform vec2 u_res; out vec4 finalColor;
float h(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
void main() {
    vec2 d = fragTexCoord - 0.5;
    vec2 ca = d * dot(d, d) * 0.006;                              // lens fringe toward the corners
    vec3 c = vec3(texture(texture0, fragTexCoord + ca).r, texture(texture0, fragTexCoord).g, texture(texture0, fragTexCoord - ca).b);
    vec2 t = 1.0 / u_res;                                         // a lens that is in focus: each pixel pushed away from its neighbours' average
    vec3 mid = texture(texture0, fragTexCoord).rgb;
    vec3 soft = (texture(texture0, fragTexCoord + vec2(t.x, 0.0)).rgb + texture(texture0, fragTexCoord - vec2(t.x, 0.0)).rgb +
                 texture(texture0, fragTexCoord + vec2(0.0, t.y)).rgb + texture(texture0, fragTexCoord - vec2(0.0, t.y)).rgb) * 0.25;
    c += clamp((mid - soft) * 0.55, -0.08, 0.08);                 // (held back at hard edges: no halos round a lamp)
    c = clamp(c, 0.0, 1.0);
    float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
    c = mix(vec3(l), c, 1.05);                                    // the city's own colours, a touch richer
    c *= mix(vec3(0.88, 0.97, 1.08), vec3(1.02, 1.0, 0.97), smoothstep(0.05, 0.6, l));   // a moonlit night: blue shadows, lamplight barely warm
    c = mix(c, c * c * (3.0 - 2.0 * c), 0.2);                     // a gentle S-curve
    c = c * 0.97 + 0.01;                                          // blacks lifted a hair
    float v = smoothstep(0.4, 1.0, distance(fragTexCoord, vec2(0.5)) * 1.3);
    c *= 1.0 - v * 0.6;                                           // vignette
    c += (h(floor(fragTexCoord * u_res) + floor(u_time * 24.0) * vec2(17.0, 31.0)) - 0.5) * 0.028;   // grain
    finalColor = vec4(c, 1.0);
})";

// The characters' reflections in standing water (game_mirror.cpp): texture0 is the depth plate, whose
// blue channel is the water; u_mirror the characters drawn upside down below it.
const char* MIRROR_FS = R"(#version 330
in vec2 fragTexCoord; out vec4 finalColor;
uniform sampler2D texture0; uniform sampler2D u_mirror;
uniform vec2 u_screen; uniform mat4 u_invView; uniform vec2 u_tanHalf; uniform float u_depthMax; uniform float u_time;
uniform vec4 u_feet[4];   // x, z on the floor, m/s, 1 (there is one)
float n1(vec2 p) {
    vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1, 0), vec2(127.1, 311.7)), dot(i + vec2(0, 1), vec2(127.1, 311.7)), dot(i + vec2(1, 1), vec2(127.1, 311.7)))) * 43758.5453);
    return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y);
}
void main() {
    vec4 pl = texture(texture0, fragTexCoord);
    if (pl.b < 0.1) discard;
    float d = (floor(pl.r * 255.0 + 0.5) * 256.0 + floor(pl.g * 255.0 + 0.5)) / 65535.0 * u_depthMax;
    vec2 ndc = vec2(fragTexCoord.x * 2.0 - 1.0, 1.0 - fragTexCoord.y * 2.0);
    vec3 P = (u_invView * vec4(ndc.x * d * u_tanHalf.x, ndc.y * d * u_tanHalf.y, -d, 1.0)).xyz;
    vec3 cam = (u_invView * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
    vec3 V = normalize(cam - P);
    vec2 slope = vec2(n1(P.xz * 7.0 + u_time * vec2(0.13, 0.07)), n1(P.zx * 7.0 - u_time * vec2(0.09, 0.12))) - 0.5;   // never quite still
    slope *= 0.022;
    for (int i = 0; i < 4; i++) {   // the rings each of them sends out, stronger the faster they wade
        if (u_feet[i].w < 0.5) continue;
        vec2 r = P.xz - u_feet[i].xy;
        float l = length(r);
        float k = (0.006 + 0.03 * min(u_feet[i].z, 3.0)) * exp(-l * 2.2);
        slope += r / max(l, 0.05) * sin(l * 34.0 - u_time * 9.0) * k;
    }
    vec2 uv = gl_FragCoord.xy / u_screen + slope * vec2(1.0, 2.2) / max(d * 0.35, 0.4);
    vec4 c = vec4(0.0);   // softer up and down than across, as water smears a reflection
    for (int k = -2; k <= 2; k++) c += texture(u_mirror, uv + vec2(0.0, float(k) * 0.0022));
    c /= 5.0;
    if (c.a <= 0.003) discard;
    float F = 0.02 + 0.98 * pow(1.0 - clamp(V.y, 0.0, 1.0), 5.0);
    float k = clamp(0.52 + 2.2 * F, 0.0, 0.94) * c.a * pl.b;
    finalColor = vec4(c.rgb / max(c.a, 1e-3) * vec3(0.78, 0.8, 0.76), k);
})";

// Rain: one sheet of falling streaks (dw/rain.hpp), its texture coordinates in metres (across the
// sheet, and height). Each column of the sheet carries drops at its own spacing and speed; a drop
// is a short streak (the blur of its fall in a frame), leaned by the wind. A streak thinner than a
// pixel (far off) fades rather than shimmers. Rain shows where there's light behind it: over a lit
// window or a lamp it glows, against the dark it all but vanishes, as it does at night.
const char* RAIN_FS = R"(#version 330
in vec2 fragTexCoord; in vec4 fragColor; out vec4 finalColor;
uniform float u_time; uniform float u_dist; uniform float u_seed;
uniform sampler2D u_plate; uniform vec2 u_screen; uniform vec4 u_win;   // (the window over the background: x0, y0, w, h)
uniform sampler2D u_scene;   // the frame so far, painting and people: what's behind each drop
float h1(float n) { return fract(sin(n * 91.345 + u_seed * 47.13) * 43758.5453); }
void main() {
    vec2 p = fragTexCoord;
    p.x += p.y * 0.12;                                   // the wind leans them
    float pitch = 0.04 + 0.008 * u_dist;                 // m between columns of drops
    float col = floor(p.x / pitch);
    float r1 = h1(col), r2 = h1(col + 13.7), r3 = h1(col + 29.1);
    float len = 0.34;                                    // m: a drop's blur in one frame
    float gap = len * (4.0 + 10.0 * r2);
    float y = p.y + u_time * 9.5 * (0.9 + 0.2 * r3) + r1 * 23.0;
    float along = mod(y, gap);                           // m up from the drop's head
    float x = (fract(p.x / pitch) - (0.25 + 0.5 * r1)) * pitch;
    float px = max(fwidth(p.x), 1e-5);                   // m per pixel on this sheet
    float core = 0.0012;                                 // m: half a drop's width
    float across = 1.0 - smoothstep(core, core + px, abs(x));
    float thin = min(1.0, (2.0 * core + 0.6 * px) / (2.0 * px));   // thinner than a pixel: fainter
    float down = smoothstep(0.0, 0.04, along) * (1.0 - smoothstep(len * 0.55, len, along));
    vec3 bg = texture(u_scene, gl_FragCoord.xy / u_screen).rgb;
    float l = dot(bg, vec3(0.2126, 0.7152, 0.0722));
    float lit = 0.1 + 0.9 * smoothstep(0.03, 0.4, l);
    float a = across * thin * down * lit * mix(0.5, 0.28, clamp(u_dist / 34.0, 0.0, 1.0));
    vec3 c = mix(vec3(0.58, 0.63, 0.7), bg * 1.8 + 0.12, 0.45);
    finalColor = vec4(c, a * fragColor.a);
})";

// Rain on the ground: a ring spreading where a drop lands, here and there all over the floor
// (the room's floor as one quad just above the street, its texture coordinates in metres on the
// floor plan), behind whatever stands in front of it, and only where the street still is; brighter where the street shines.
const char* SPLASH_FS = R"(#version 330
in vec2 fragTexCoord; in vec4 fragColor; out vec4 finalColor;
uniform float u_time; uniform vec3 u_cam; uniform vec3 u_fwd;
uniform sampler2D u_plate; uniform sampler2D u_depth; uniform float u_depthMax; uniform vec2 u_screen; uniform vec4 u_win;
float h2(vec2 c, float k) { return fract(sin(dot(c, vec2(127.1, 311.7)) + k * 74.7) * 43758.5453); }
void main() {
    vec2 p = fragTexCoord;
    float cell = 0.32;
    vec2 c = floor(p / cell);
    float period = 0.45 + 0.9 * h2(c, 1.0);
    float life = 0.16;
    float t = mod(u_time + h2(c, 2.0) * period, period);
    if (t > life) discard;
    vec2 centre = (c + 0.2 + 0.6 * vec2(h2(c, 3.0), h2(c, 4.0))) * cell;
    float k = t / life;
    float r = 0.012 + 0.06 * k;
    float d = abs(length(p - centre) - r);
    float px = max(fwidth(p.x), 1e-5);
    float ring = 1.0 - smoothstep(0.004, 0.004 + px, d);
    vec2 uv = u_win.xy + vec2(gl_FragCoord.x / u_screen.x, 1.0 - gl_FragCoord.y / u_screen.y) * u_win.zw;
    vec2 rg = floor(texture(u_depth, uv).rg * 255.0 + 0.5);      // no street painted there (a hole in it): nothing to land on
    float own = dot(vec3(p.x, 0.0, p.y) - u_cam, u_fwd);
    if ((rg.r * 256.0 + rg.g) / 65535.0 * u_depthMax > own * 1.04 + 0.3) discard;
    vec3 bg = texture(u_plate, uv).rgb;
    float l = dot(bg, vec3(0.2126, 0.7152, 0.0722));
    float far = 1.0 - smoothstep(14.0, 26.0, distance(vec3(p.x, 0.0, p.y), vec3(u_cam.x, 0.0, u_cam.z)));
    float a = ring * (1.0 - k) * far * (0.15 + 0.85 * smoothstep(0.03, 0.3, l)) * 0.6 * min(1.0, 0.012 / px);
    finalColor = vec4(mix(vec3(0.7, 0.74, 0.8), bg * 1.6 + 0.15, 0.5), a);
})";

}  // namespace dw::shaders

