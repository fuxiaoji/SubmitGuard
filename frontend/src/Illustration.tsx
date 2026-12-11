// Editorial diagram, drawn as a manuscript with linked marginal annotations.
const rows = (x:number, y:number, w:number, count:number, offset = 0) =>
  Array.from({length:count}, (_, i) => <rect key={i} x={x} y={y+i*8} width={w * [1, .93, .99, .89, .97, .72, .93, .49][(i+offset)%8]} height="2.8" rx="1.4" fill="#B9C6DE" />)

export default function Illustration() {
  return <svg className="illustration" viewBox="0 0 562 490" role="img" aria-label="稿件的摘要、正文与图表分别连接到规则和文件证据">
    <defs>
      <pattern id="dots" width="18" height="18" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="#BCD1F0"/></pattern>
      <filter id="paper" x="-40%" y="-30%" width="190%" height="190%"><feDropShadow dx="3" dy="15" stdDeviation="16" floodColor="#244A95" floodOpacity=".13"/><feDropShadow dx="0" dy="2" stdDeviation="1.8" floodColor="#224580" floodOpacity=".08"/></filter>
      <filter id="note" x="-30%" y="-40%" width="165%" height="200%"><feDropShadow dx="0" dy="5" stdDeviation="6" floodColor="#224580" floodOpacity=".12"/></filter>
      <radialGradient id="fade"><stop offset=".26" stopColor="white"/><stop offset="1" stopColor="black"/></radialGradient>
      <mask id="edge"><rect width="562" height="490" fill="url(#fade)"/></mask>
    </defs>
    <rect width="562" height="490" fill="url(#dots)" mask="url(#edge)"/>
    <g stroke="#C4D4EF" strokeWidth="1.2" fill="none">
      <path d="M31 101h490M52 401h457M109 30v408M440 61v397" strokeDasharray="3 7"/>
      <path d="M103 101h12m-6-6v12m325-6h12m-6-6v12M103 401h12m-6-6v12m325-6h12m-6-6v12" stroke="#7B9AD6" strokeWidth="1.6"/>
    </g>
    <g transform="rotate(-9 278 253)">
      <rect x="132" y="70" width="281" height="356" rx="8" fill="#E4EDFF" stroke="#ABC5F9" />
      <path d="M150 98h198M150 109h165M151 368h199M151 381h201M151 394h117" stroke="#BDD4FB" strokeWidth="3"/>
    </g>
    <g transform="rotate(9 299 237)">
      <rect x="167" y="58" width="271" height="351" rx="7" fill="#C4D9FF" stroke="#9ABDFF"/>
      <path d="M406 90h13m-13 9h13m-13 9h13m-13 9h13m-13 9h13" stroke="#F4F8FF" strokeWidth="3"/>
    </g>
    <g transform="rotate(-2 271 245)">
      <rect x="136" y="47" width="277" height="366" rx="7" fill="white" filter="url(#paper)"/>
      <rect x="136" y="47" width="277" height="366" rx="7" fill="none" stroke="#C3D1EA"/>
      <path d="M162 78H387" stroke="#BCCAE1"/>
      <text x="162" y="71" fill="#506483" fontFamily="Georgia, serif" fontSize="9.5" fontStyle="italic">Research article</text>
      <path d="M350 68h37" stroke="#A6BADB" strokeWidth="3"/>
      <text x="161" y="112" fill="#1E3557" fontFamily="Georgia, serif" fontWeight="bold" fontSize="24">Manuscript</text>
      <rect x="161" y="124" width="82" height="4" rx="2" fill="#A3B5D0"/>
      <rect x="248" y="124" width="65" height="4" rx="2" fill="#A3B5D0"/>
      <rect x="156" y="143" width="237" height="63" rx="3" fill="#F1F5FF" stroke="#A1BFFB" strokeDasharray="4 3"/>
      <text x="165" y="159" fill="#285AC3" fontFamily="Georgia, serif" fontSize="12" fontWeight="bold">Abstract</text>
      {rows(165,168,218,4)}
      <text x="162" y="227" fill="#384F70" fontFamily="Georgia, serif" fontWeight="bold" fontSize="11.5">1. Introduction</text>
      {rows(162,236,102,8)}
      {rows(162,308,102,8,2)}
      <rect x="279" y="221" width="109" height="68" rx="2" fill="#F8FAFF" stroke="#DFE7F8"/>
      <path d="M288 238h90m-90 14h90m-90 14h90" stroke="#DCE5F7" strokeDasharray="3 3"/>
      <path d="M288 232v46h91" fill="none" stroke="#A8BBDB"/>
      <path d="M289 270 305 255 319 261 333 245 348 252 363 237 377 230" stroke="#426FE7" strokeWidth="2.4" fill="none" strokeLinecap="round" strokeLinejoin="round"/>
      <path d="M289 273 305 268 319 270 333 260 348 263 363 254 377 250" stroke="#99B5EA" strokeWidth="1.8" fill="none" strokeLinecap="round"/>
      <text x="279" y="302" fill="#657999" fontFamily="Georgia, serif" fontStyle="italic" fontSize="9">Figure 1.</text>
      {rows(279,312,108,7,1)}
      <path d="M162 383h225" stroke="#DCE5F3"/>
      <text x="273" y="400" fill="#7C91AF" fontFamily="Georgia, serif" fontSize="10">1</text>
    </g>
    <g fill="none" stroke="#3D6AE3" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round">
      <path d="M389 152h34l23-28h26"/>
      <circle cx="389" cy="152" r="4" fill="white" strokeWidth="2.4"/>
      <path d="M182 281h-45l-22 28H80"/>
      <circle cx="182" cy="281" r="4" fill="white" strokeWidth="2.4"/>
    </g>
    <g filter="url(#note)">
      <rect x="410" y="92" width="123" height="43" rx="9" fill="white" stroke="#CDDCF6"/>
      <path d="M426 107h6q3 0 3 2 0-2 3-2h6v13h-6q-3 0-3 2 0-2-3-2h-6zM435 109v13" fill="none" stroke="#285EE5" strokeWidth="1.7" strokeLinejoin="round"/>
      <text x="453" y="119" fill="#264778" fontSize="14" fontWeight="600">投稿指南</text>
      <rect x="18" y="292" width="120" height="43" rx="9" fill="white" stroke="#CDDCF6"/>
      <path d="m40 308-6 6 6 6m9-12 6 6-6 6m-6 1 3-14" fill="none" stroke="#285EE5" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"/>
      <text x="65" y="319" fill="#264778" fontSize="14" fontWeight="600">源码核验</text>
    </g>
    <g transform="translate(365 324) rotate(7 50 50)" filter="url(#paper)">
      <path d="M8 12 51 1l42 11v42c0 22-26 40-42 47C33 94 8 78 8 54Z" fill="#255BE5" stroke="white" strokeWidth="4"/>
      <path d="M51 8v85C68 85 87 70 87 53V17Z" fill="#184DCD"/>
      <path d="m30 50 14 14 28-30" fill="none" stroke="white" strokeWidth="8" strokeLinecap="round" strokeLinejoin="round"/>
    </g>
  </svg>
}

