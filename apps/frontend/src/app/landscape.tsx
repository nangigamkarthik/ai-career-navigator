const trees = [
  [78, 242, 0.45],
  [134, 238, 0.7],
  [148, 230, 0.48],
  [199, 221, 0.44],
  [225, 215, 0.7],
  [249, 210, 0.5],
  [272, 209, 0.62],
  [412, 202, 0.45],
  [426, 204, 0.63],
  [440, 201, 0.44],
  [479, 195, 0.95],
  [497, 192, 0.66],
  [522, 188, 1.27],
  [538, 180, 0.8],
  [562, 177, 1.5],
  [591, 168, 1.25],
  [610, 170, 1.85],
];
export default function Landscape() {
  return (
    <svg
      className="landscape"
      viewBox="0 0 620 248"
      preserveAspectRatio="xMaxYMax meet"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="mist">
          <stop stopColor="white" stopOpacity="0" />
          <stop offset=".36" stopColor="white" />
        </linearGradient>
        <mask id="fade">
          <path fill="url(#mist)" d="M0 0H620V248H0Z" />
        </mask>
        <linearGradient id="hill" x2=".6" y2="1">
          <stop stopColor="#65b299" />
          <stop offset="1" stopColor="#288571" />
        </linearGradient>
        <linearGradient id="sun" x2="0" y2="1">
          <stop stopColor="#ffd78b" />
          <stop offset="1" stopColor="#ffefbb" />
        </linearGradient>
        <path
          id="pine"
          d="m0 0-1-9-12 2 7-11-5 1 7-12-4 1 8-21 8 21-4-1 7 12-5-1 7 11-12-2L1 0Z"
        />
      </defs>
      <g mask="url(#fade)">
        <circle cx="402" cy="94" r="51" fill="url(#sun)" />
        <g fill="#fff" opacity=".84">
          <path d="M152 84q4-7 24-6 9-16 25-10 15-24 38 1 18-5 25 7 24 1 25 8Z" />
          <path d="M464 61q1-5 13-6 6-12 19-9 12-18 30 1 13-4 20 8 18 0 20 6Z" />
          <path d="M307 101q12-10 25-6 8-12 26-1 23-1 26 7Z" />
        </g>
        <g fill="none" stroke="#49796b" strokeWidth="2" strokeLinecap="round">
          <path d="M291 55q6-2 10 4 2-7 10-8M322 38q4-1 7 3 2-5 7-5M343 65q5-1 7 3 2-5 7-6" />
        </g>
        <path
          fill="#bfdfca"
          d="m0 189 106-32 85-36 34 11 44-12 30 7 69-27 39 14 51-19 38 4 80-23 44 7v165H0Z"
        />
        <path
          fill="#8ecbb4"
          d="m0 207 158-64 55 7 60-22 33 9 46-11 54-28 38 19 44-7 61 29 71-20v129H0Z"
        />
        <path
          fill="#6ab19d"
          d="m190 192 59-37 48-14 43 7 34-26 37-10 54-42 32 28 26 10 29 26 68-17v131H190Z"
        />
        <path
          fill="#d9f0d9"
          d="m410 114 55-44 32 28 21 10-27-5-10-9-5 7-12-14-16 20 1-12Z"
        />
        <path
          fill="#509b8b"
          d="m463 87 12 15 6-8 10 9 28 6 43 34-55 15-67-23 18-26Z"
        />
        <path
          fill="#388d80"
          d="m334 190 60-46 24-7 41-27 50 34 41-30 70-27v161H330Z"
        />
        <path
          fill="#99cfa4"
          d="M0 186Q138 122 272 162T493 152L620 121V248H0Z"
        />
        <path
          fill="#72b08a"
          d="M0 216Q100 167 205 173T387 181Q510 161 620 109V248H0Z"
        />
        <path
          fill="url(#hill)"
          d="M0 190Q100 155 233 183T416 182T620 140V248H0Z"
        />
        <path
          fill="#aad48f"
          d="M102 248Q209 192 357 181Q416 177 444 164Q429 188 473 209L548 248Z"
        />
        <path
          fill="#fff2c5"
          d="M252 248C257 210 406 218 365 203S349 184 419 176Q470 170 404 156Q469 168 438 176C415 182 332 187 379 199S406 219 364 226Q310 232 312 248Z"
        />
        <g fill="#23715e">
          {trees.map(([x, y, s]) => (
            <use
              key={x}
              href="#pine"
              transform={`translate(${x} ${y}) scale(${s})`}
            />
          ))}
        </g>
        <path
          fill="#20745f"
          d="M0 248Q102 199 189 220L242 248ZM378 248Q446 195 532 181T620 154V248Z"
        />
        <g fill="#125848">
          <use href="#pine" transform="translate(552 219) scale(1.7)" />
          <use href="#pine" transform="translate(584 204) scale(2.3)" />
          <use href="#pine" transform="translate(518 228) scale(1.25)" />
          <path d="M439 248Q553 190 620 179V248Z" />
        </g>
      </g>
    </svg>
  );
}
