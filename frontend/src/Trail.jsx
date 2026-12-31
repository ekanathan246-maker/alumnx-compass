import React from "react";
export default function Trail() {
  const trees = (x, y, w, count, scale, color) =>
    Array.from({ length: count }, (_, i) => {
      const h = (0.22 + Math.abs(Math.sin(i * 72 + 9)) * 0.78) * scale;
      return (
        <use
          key={i}
          href="#pine"
          fill={color}
          transform={
            "translate(" +
            (x + (i * w) / count) +
            " " +
            (y + Math.sin(i * 0.8) * 5) +
            ") scale(" +
            h +
            ")"
          }
        />
      );
    });
  return (
    <svg
      className="trail"
      viewBox="0 0 720 180" preserveAspectRatio="xMidYMax slice"
      role="img"
      aria-label="A winding trail leading to a mountain summit at sunrise"
    >
      <defs>
        <linearGradient id="sky" x2="0" y2="1">
          <stop stopColor="#a1dfd6" />
          <stop offset=".66" stopColor="#feeaba" />
          <stop offset="1" stopColor="#ffc985" />
        </linearGradient>
        <linearGradient id="rock" x2=".4" y2="1">
          <stop stopColor="#469590" />
          <stop offset="1" stopColor="#8ac0a5" />
        </linearGradient>
        <path
          id="pine"
          d="M0 0L0 -10L-12 -10L-5 -23L-10 -21L-4 -34L-8 -31L0 -54L8 -31L4 -34L10 -21L5 -23L12 -10L1 -10L1 0Z"
        />
        <filter id="paper">
          <feTurbulence
            type="fractalNoise"
            baseFrequency=".65"
            numOctaves="3"
            stitchTiles="stitch"
          />
        </filter>
      </defs>
      <path fill="url(#sky)" d="M0 0H720V180H0Z" />
      <circle cx="462" cy="62" r="49" fill="#fff0bf" opacity=".5" />
      <circle cx="462" cy="62" r="35" fill="#fff7d5" />
      <g fill="#fff9df" opacity=".8">
        <path d="M37 38q45 -3 56 -9q17 -15 39 0q14 -6 33 4l58 5ZM527 28l41 -4q15 -12 32 -2q24 -6 39 2l44 4ZM267 54l32 -3q19 -11 36 -1l35 4Z" />
      </g>
      <path
        fill="#b3c9ab"
        d="M0 68L76 47L166 93L225 59L261 78L305 64L335 81L391 63L441 88L524 49L571 73L621 35L720 70V180H0Z"
      />
      <path
        fill="url(#rock)"
        d="M0 62L94 87L181 35L211 54L222 52L298 105L343 80L364 78L405 42L421 59L432 63L489 102L562 60L610 92L720 38V180H0Z"
      />
      <path
        fill="#267574"
        d="M181 35L226 101L305 125L211 54L222 52L205 51ZM405 42L397 67L423 99L409 93L446 122L493 105L433 63L421 59Z"
      />
      <path
        fill="#fff3d7"
        d="M137 61L181 35L211 54L222 52L241 66L216 61L209 65L183 50L174 60L165 56L151 65L158 56ZM361 81L405 42L421 59L432 63L452 80L424 67L418 72L405 57L399 69L392 67L379 82L380 72Z"
      />
      <path
        fill="#4d9e87"
        d="M0 73Q105 61 238 116L332 94L426 122L585 92L720 58V180H0Z"
      />
      <path fill="#fce4a2" d="M155 117H526L495 145H181Z" />
      <path
        fill="#307d6c"
        d="M0 77Q148 91 293 137H0ZM720 74Q537 87 409 137H720Z"
      />
      {trees(0, 105, 180, 35, 0.54, "#307d6c")}
      {trees(562, 103, 165, 32, 0.62, "#307d6c")}
      <path fill="#84b673" d="M0 131Q147 109 341 143Q494 101 720 125V180H0Z" />
      <path
        fill="#468c63"
        d="M0 112C149 113 224 154 380 150S554 100 720 117V180H0Z"
      />
      <path
        fill="#f7ca7f"
        d="M285 180C287 153 474 156 396 142Q302 132 409 117Q335 133 413 139C500 149 369 163 361 180Z"
      />
      <g stroke="#244846" strokeWidth="2" fill="none">
        <path d="M405 43V13" />
        <path d="M292 31q6 -2 10 4q3 -6 10 -6M323 22q4 0 7 4q3 -5 8 -4M266 44q5 -2 9 3q3 -5 8 -4" />
      </g>
      <path fill="#fa6848" d="M406 13l27 6 -27 6Z" />
      <path
        fill="#18584f"
        d="M0 108Q119 114 258 180H0ZM720 92Q597 111 453 180H720Z"
      />
      {trees(0, 151, 135, 20, 1.36, "#18584f")}
      {trees(607, 146, 118, 17, 1.62, "#18584f")}
      <path fill="#0b403d" d="M0 142L182 180H0ZM720 126L550 180H720Z" />
      {trees(0, 184, 89, 9, 2.6, "#0b403d")}
      {trees(627, 182, 100, 11, 2.4, "#0b403d")}
      <path d="M0 0H720V180H0Z" filter="url(#paper)" opacity=".08" />
    </svg>
  );
}
