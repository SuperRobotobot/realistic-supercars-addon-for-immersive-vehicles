#version 330

// Lights whatever is in front of each car, worked out for every pixel from the depth of the finished scene.
#define CARS 4

uniform sampler2D SceneSampler;
uniform sampler2D DepthSampler;

layout(std140) uniform HeadLampInfo {
    mat4 InvView;       // camera space to world directions
    vec4 Setup;         // number of cars, 1 when depth already runs 0..1 in clip space
    vec4 Nose[CARS];    // point between the lamps, relative to the camera; w = brightness
    vec4 Ahead[CARS];   // direction of travel; w = distance of each lamp from the middle
    vec4 Up[CARS];
    vec4 ReachA[CARS];  // how far the light gets, in 8 directions from left to right
    vec4 ReachB[CARS];
};

in vec2 texCoord;
flat in mat4 invProj;

out vec4 fragColor;

float beam(vec3 d) {
    float across = d.x / max(d.z, 0.1), high = d.y / max(d.z, 0.1);
    float a = across / 0.40;
    return exp(-a * a) * (1.0 - smoothstep(0.12, 0.48, high));
}

float reach(int i, float t) {
    float v[8] = float[8](ReachA[i].x, ReachA[i].y, ReachA[i].z, ReachA[i].w, ReachB[i].x, ReachB[i].y, ReachB[i].z, ReachB[i].w);
    t = clamp(t, 0.0, 1.0) * 7.0;
    int k = min(int(t), 6);
    return mix(v[k], v[k + 1], smoothstep(0.0, 1.0, t - float(k)));
}

void main() {
    float depth = texture(DepthSampler, texCoord).r;
    vec4 v = invProj * vec4(texCoord * 2.0 - 1.0, Setup.y > 0.5 ? depth : depth * 2.0 - 1.0, 1.0);
    vec3 pos = mat3(InvView) * (v.xyz / v.w);
    vec3 normal = cross(dFdx(pos), dFdy(pos));
    normal /= max(length(normal), 1e-9);
    if (dot(normal, pos) > 0.0) normal = -normal;
    if (depth >= 1.0) discard;

    float light = 0.0;
    for (int i = 0; i < int(Setup.x); i++) {
        vec3 rel = pos - Nose[i].xyz, z = Ahead[i].xyz, y = Up[i].xyz, x = cross(y, z);
        vec3 p = vec3(dot(rel, x), dot(rel, y), dot(rel, z));
        if (p.z < 0.05 || p.z > 46.0) continue;
        float l = beam(p - vec3(Ahead[i].w, 0.0, 0.0)) + beam(p + vec3(Ahead[i].w, 0.0, 0.0));
        float far = length(p);
        l *= smoothstep(0.2, 5.0, p.z) * (1.0 - smoothstep(8.0, 46.0, far)) * 0.7;
        float r = reach(i, atan(p.x, p.z + 2.0) / 1.4 + 0.5);
        l *= 1.0 - smoothstep(r + 1.5, r + 5.0, far);
        vec3 toLamp = normalize(Nose[i].xyz + y * 1.5 - pos);
        light += l * Nose[i].w * mix(0.45, 1.0, smoothstep(-0.15, 0.25, dot(normal, toLamp)));
    }
    if (light < 0.004) discard;

    vec3 scene = texture(SceneSampler, texCoord).rgb;
    float bright = dot(scene, vec3(0.299, 0.587, 0.114));
    // dark things gain a lot, things that are already well lit gain little
    vec3 lit = scene * (1.0 + 5.5 * light) / (1.0 + 7.0 * light * bright) * mix(vec3(1.0), vec3(1.10, 1.04, 0.70), min(light, 1.0));
    lit += vec3(0.010, 0.010, 0.009) * light;
    float noise = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5;    // hides banding in the soft edges
    fragColor = vec4(lit + noise / 255.0, 1.0);
}
