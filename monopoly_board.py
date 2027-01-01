# SPDX-License-Identifier: BSD-2-Clause
"""The board for ?monopoly: its squares, and a picture of it.

The places and artwork are Redwood's own. monopoly.py draws the players, owners
and buildings on top. Don't edit the data at the bottom by hand."""

# Color -> what a house there costs
HOUSE_COSTS = {
    "Moss": 50,
    "Sky": 50,
    "Rose": 100,
    "Orange": 100,
    "Red": 150,
    "Gold": 150,
    "Green": 200,
    "Violet": 200,
}

# (kind, name, price or tax, color), clockwise from Start in the bottom right
SQUARES = [
    ("start", "Start", 0, ""),
    ("street", "Fern Hollow", 60, "Moss"),
    ("campfire", "Campfire", 0, ""),
    ("street", "Mushroom Row", 60, "Moss"),
    ("tax", "Park Fee", 200, ""),
    ("station", "South Station", 200, ""),
    ("street", "Otter Creek", 100, "Sky"),
    ("trail", "Trail Marker", 0, ""),
    ("street", "Heron Pond", 100, "Sky"),
    ("street", "Trout Landing", 120, "Sky"),
    ("jail", "Jail", 0, ""),
    ("street", "Foxglove Lane", 140, "Rose"),
    ("street", "Bluebell Walk", 140, "Rose"),
    ("utility", "Old Sawmill", 150, ""),
    ("street", "Thistle Way", 160, "Rose"),
    ("station", "West Station", 200, ""),
    ("street", "Acorn Alley", 180, "Orange"),
    ("campfire", "Campfire", 0, ""),
    ("street", "Chestnut Court", 180, "Orange"),
    ("street", "Walnut Street", 200, "Orange"),
    ("rest", "Rest Stop", 0, ""),
    ("street", "Badger Bend", 220, "Red"),
    ("street", "Raccoon Road", 220, "Red"),
    ("trail", "Trail Marker", 0, ""),
    ("street", "Moose Crossing", 240, "Red"),
    ("station", "North Station", 200, ""),
    ("street", "Honey Hill", 260, "Gold"),
    ("utility", "River Dam", 150, ""),
    ("street", "Maple Grove", 260, "Gold"),
    ("street", "Amber Ridge", 280, "Gold"),
    ("arrest", "Go to Jail", 0, ""),
    ("street", "Cedar Heights", 300, "Green"),
    ("street", "Spruce Summit", 300, "Green"),
    ("campfire", "Campfire", 0, ""),
    ("street", "Juniper Peak", 320, "Green"),
    ("station", "East Station", 200, ""),
    ("trail", "Trail Marker", 0, ""),
    ("street", "Canopy Terrace", 350, "Violet"),
    ("tax", "Gift Shop", 100, ""),
    ("street", "Redwood Manor", 400, "Violet"),
]

WIDTH, HEIGHT = 1232, 880
SQUARE_WIDTH, SQUARE_HEIGHT = 112, 80
BACKGROUND = (222, 232, 212)  # the middle of the board

# For writing money: one string per row, 0 (clear) to 5 (solid)
GLYPHS = {
    "0": [
        "000000000000000", "000001332100000", "000145555530000", "000455555553000",
        "003555313555200", "005553000455400", "015552000355500", "025551000255510",
        "035551000255510", "035551000255520", "035551000255520", "025551000255510",
        "025552000355500", "015553000455400", "004555001555300", "001555545555000",
        "000255555551000", "000024555310000", "000000000000000", "000000000000000",
    ],
    "1": [
        "000000000000000", "000001111100000", "001355555300000", "001555555300000",
        "001543555300000", "000100455300000", "000000455300000", "000000455300000",
        "000000455300000", "000000455300000", "000000455300000", "000000455300000",
        "000000455300000", "000000455300000", "000111555311100", "001555555555500",
        "001555555555500", "001444444444300", "000000000000000", "000000000000000",
    ],
    "2": [
        "000000000000000", "000022332100000", "003555555530000", "004555555554000",
        "004532135555100", "003000003555200", "000000002555200", "000000002555100",
        "000000004554000", "000000035551000", "000000355520000", "000003555200000",
        "000035552000000", "000355520000000", "003555311111100", "005555555555300",
        "005555555555300", "003444444444200", "000000000000000", "000000000000000",
    ],
    "3": [
        "000000000000000", "000123332100000", "003555555541000", "003555555554000",
        "003421135555100", "000000003555200", "000000002555100", "000000014554000",
        "000034455541000", "000035555530000", "000034455554000", "000000004555200",
        "000000001555300", "000000000555300", "013100003555300", "015554455555100",
        "015555555552000", "002455554310000", "000000000000000", "000000000000000",
    ],
    "4": [
        "000000000000000", "000000011110000", "000000255552000", "000000455552000",
        "000003555552000", "000015545552000", "000045415552000", "000255215552000",
        "000454015552000", "003551015552000", "015530015552000", "035511125552100",
        "035555555555520", "035555555555520", "034444445554420", "000000015552000",
        "000000015552000", "000000014441000", "000000000000000", "000000000000000",
    ],
    "5": [
        "000000000000000", "001111111111000", "002555555554000", "002555555554000",
        "002554444443000", "002553000000000", "002553000000000", "002555555410000",
        "002555555552000", "002554455555100", "001200003555300", "000000000555400",
        "000000000455400", "000000000555400", "004200003555300", "005554455555100",
        "005555555552000", "001345555310000", "000000000000000", "000000000000000",
    ],
    "6": [
        "000000000000000", "000000123321000", "000014555555100", "000155555555100",
        "000555521124100", "002555100000000", "004553000000000", "005552244320000",
        "015555555553000", "015555545555300", "015555100455500", "015554000255510",
        "005554000255510", "004554000255510", "003555100455400", "000555434555200",
        "000155555553000", "000013555420000", "000000000000000", "000000000000000",
    ],
    "7": [
        "000000000000000", "001111111111100", "015555555555400", "015555555555400",
        "014444444555300", "000000003555100", "000000005553000", "000000025551000",
        "000000045540000", "000000155520000", "000000355500000", "000000555300000",
        "000002555100000", "000004554000000", "000015552000000", "000035550000000",
        "000055530000000", "000244410000000", "000000000000000", "000000000000000",
    ],
    "8": [
        "000000000000000", "000012333200000", "000355555552000", "002555555555100",
        "004555102555300", "005553000455400", "004553000455300", "003555102555100",
        "000355555552000", "000145555531000", "002555434555100", "005553000455400",
        "015551000355500", "015551000355500", "015553000455500", "004555434555300",
        "001555555554000", "000134555430000", "000000000000000", "000000000000000",
    ],
    "9": [
        "000000000000000", "000002332000000", "000255555520000", "002555555552000",
        "005554114555000", "015551001555200", "025551000555400", "025551000555400",
        "025552001555500", "005555224555500", "002555555555500", "000255554455400",
        "000001210455400", "000000001555200", "001100004555000", "003543455552000",
        "003555555530000", "001455554100000", "000000000000000", "000000000000000",
    ],
    "$": [
        "000000000000000", "000000251000000", "000000251000000", "000002353210000",
        "000355555555000", "002555555555000", "004552251124000", "005551251000000",
        "004554351000000", "003555555320000", "000455555554000", "000024555555300",
        "000000252455400", "000000251155500", "004200251255400", "005554454555200",
        "004555555553000", "000123454310000", "000000251000000", "000000251000000",
    ],
    ",": [
        "00000000", "00000000", "00000000", "00000000", "00000000", "00000000", "00000000",
        "00000000", "00000000", "00000000", "00000000", "00000000", "00000000", "00000000",
        "00045520", "00055530", "00055530", "00055520", "00155400", "00255100", "00453000",
        "00220000", "00000000", "00000000",
    ],
}

# The color table, then one byte per pixel, compressed
PALETTE = (
    "f7f1e2f6f1e2f6f0e2f6f0e1f5f0e1f5efe0f4eedff2ecdef1ebdcefe9dadee8d4fae2c4ede7d9ece6d8eae4d6e8e3d4"
    "f6dfc1f4dcbfe8dcbef3dbbeedd6baf0cc48d6e4f0dce6d2e7e1d3e5dfd1e4ded0dfdfcfe3dbc5dfd9cbded6c1dbd5c8"
    "d9d4c6dcd1bcd6d0c3dacaafd3e0ddccd8cfced0c1c4d2d3d3cdc0d1cabbcacac1cec7b6cac5b8cac2afc6c1b4c2c2b4"
    "c3beb2b2c6b2b8c1c1a7bea778bee2c9baa2c3bdb1c3b89fc1bcafbdb9acbeb4a3b9b4a8b8b2a7b7b0a4b9ab94ee963e"
    "b2b6acb3ada2b1ab9fabb4b39fb0a1aea89baba598a3a7a189a490aea18da7a297a5a095a69c8ca19d929f998d989c96"
    "aa96789c968bde78a89b9487989389978f808f918b908c818f8a808f887b8b867d8984798a7b687d8d8383827c858077"
    "688048847e74817a6f7d776d7e756676777077736d787165746e646e706b716c656f6a616b69636b655b3a9258578065"
    "3c6c4f65635d6460592c6042625d565c5c605c5e5d5b5c5bd048406852aa704e34605a525c58515c554d58565056534d"
    "575149535049524d464f4c474e49424c463f4947424a443b48433d46443d46413a423f39413c363e3b363c38333b3631"
    "39353038332e35322d332f2a312d282f2b272d29252b27232a262229252128242027241f28231f27231f27231e26221e"
)
PIXELS = (
    'c-ri}3s)N1y1zU3qP@mwFIOKgWH2<CC}b03yN4+4Wk=J|R)TI%P>FWpFeaL4-02wC>T{09yJ;idQBn7w{eIQ+&blBdDj<?Xf'
    '6o{SR24Ogn$*KPuSEm^09S<Eq(b!nB$ec+mzPwM|M~uzREYksq(byxNhSH8FWKoO+b{4Ld<LJvXYd((2A{!a@ELptpTTGF8G'
    'Htx!DsLpd<LJvXYd((2A{!a@ELptpTTGF8GHtx!DsLpd<LJvXYd((2A{!a@ELptpGBf!U|^u@{_&+HRVDiRH)F4!<mTS5x(%'
    'P5<+HNqDxu3>tUW4Q`<L?c(evkJd3lw}|Il}7tKl>F?CScgb$IMm>nVQG7#IjX{j_?!WOXuLpS_gBq5RdymUdB}b|?WlB!6!'
    '11pNY^o#nGiZDiS<kY&%mJSw9FRc%Dwd3k>lJqq`kwi-Tz&#tV`CW!(>4H5lvq>Ny^^vQd>gqGs>*_*0KdX<}d`^huu(2}Rm'
    'o>rBN(pak!w2f11Zb?^e^*r^p-sWe|_^?V^tA2S_4WET^r?T<`y{>F&sjTeItL*6Rkl|QM*^$ozU-HTh1MIV-l`S1|^_>=WT'
    'uZkUUCX1g?lSlcKD$ajdq$fLYz`Ji)w8ZDH9S-O!peCP;<JXXXHVE_4Q!l?`0QnFAODrC&@OS5w?;dG`F0s;bjj5d^hzGWs9'
    'aF>%P#*P&3!^E|A!76&Pwm96ETc>%^_F|eLkc+bNfEpt;~B%A@SJ^RX#tMW1j_AF3^HpJss${^Mz0Tzc^Z3+ddY+X+8tsd!6'
    'rMiJodf8AoXc%5&8(C0_o&bUWxX+S{eo+qo-rvH0w-G2hmGe(YmwwN}w^?(K$>mo!|hlyF-QiMF2Qmdw)A>f4L-v}Bd4pV0d'
    'KE}B0pJ&{zBpWYch+w0&EEHAHvUWfavd;9I$zy3)fE4`0+_2&=#t{3!N-I!iHiWr|=_4A4JzVGzTvd<1x<vtx9eRA8sTlLGn'
    'Pl?YIzi`p8WSpJ_efEoto1R?QXa0Q}%gvpo#aS=CyuA}xooEOt-&Vg_B`$L+^=F5Bxw)^X>j}Nd&E5CIXAyn&j-PdW+1aCi9'
    '`o7j18R{z3$E;t^=AQATiy&UOnd1?8LgjEe}?N1>3y$0^HFu~s~s9{pieSbs|wbi&9YNkX(H&e;q_fV>+PaGdwKgWjtFOI?A'
    '0r7g{XQpyYIgpR$upqUno91@E`f?U=Kcv=rh(+WnitPo6C>kKC7h7JoZ`0O6jw0|5{nzG`)TO`t_sJS_g3bA-(U{XS32J?Gb'
    '&}z&;z-ebz;vTE`OMGp-Q(iyvQcTR`<~u92Ii`%h`2K`Gdd4!1VUv+l-dpdojjx~kS?d2_S+8Oocd`|J@-^NZs?%X{7;eHOA'
    '(Y2WOi&v#z%yY6&U!e>bD>iMjd{LdO*(eUlPy<Zv*wv}ayUtZGK{mG;9<^T=co==F+a@VQh_7Zo@2sD%sKP=|n-_aUa-^iM~'
    'zi!KZ8<bn^;}@@_{tjrrAr_w%c|0DsJ$%`OH|Nwd)aLQ@I13}Litx5$>B%>@<;0pP|Hg;dQ=b}XRkn8`CZF9|qrk#RpE2ySk'
    'd<nGjTiLiodx<I3Pcf~wRzn9zsci?;sa&4hKJj;PhVf_?TYex;M~g=*&b*3(i}@c_)b!qhu?V0g)m!=HZoZ<gy{9w#CiP{dD'
    '?g%$5TEf`%;AH@uU@aKPX3aMxv*uXXo!gd+}N4MkdtL=}5bvU-*>TgedfQDvqx?e%u+(p^@J53;WFC@tDGwOnNh-ItM*o$Ax'
    '^B+qci!*zd}HdcZxy)CNt(FI+Apn%CO{a;yDxxO8Ek-EZK28CCLML)R1e^huY}ZKFYr&-B;4o$RUcL^iuV;WkgL;Wb*H)hMk'
    'Xy<y9isNmEyG%YvZHbz<%;cds#Q{KFm9iz{FP!4fC(yAO<ipFPUT$f*_)aRFVJi7C!l3(1(;|G16?4`y_LRRJ}s~^eDI$Fx|'
    '^o>vV8GkgJNcTna18iE6-F|w`@Y%9E%Ikr1uSb|@K746A@%O!n`hyGl<!>RIf7^ew(HQZi=vl6a(`Pj_D@6J6luyY%cFaCy6'
    ')cY_M>R;bv8U%zdSlwoI5*n&WTp6GeyLHuYHp$vzf8xD+qfdnDy3i4XG28C6unGYQJsUA)OazUNo};s*2VizpX%LcRll@$sZ'
    'r7Gr?knc>8dViD9NqnWewFy9Pji*c2~=d(PwiRP2^?yyWEfEX{_%wNik)#wPn}y?@@Y_yEa9n*H@T2i`473HfN5S`M18^#Xl'
    '>iddt7NZAWiA&u7inRjL!l$L@A3zfP-nH}iXnU7dVwWi+`P`HOFGxZ8M{wcg0P)W4_Z+QYz2{wZs3Hw%$f*C~&Qe;=Ku=zMm'
    'G<DHH^T3}E-W={n_fiODd#}eh8owXVI`I3y&lquC-FKX(uofZ04#V&V~QKUAyUFGtm9)140c2iA#+UY*q%20f!ojtkF$3rwy'
    'U&Q86bB5XSnGBXD;n>-)uhlZzI!o^Qo1BV%R)aYitIvWd-*h_V7pTVFoFy!B$2IjSp+4g;(M5bVXdb5ld6<Ru{N0fW6goTkf'
    'P>#nPN=+YhL%$F?{ZCjfveGA?ktbZXMuxTVkN*n)4ryhq|I&Be0G$LA84k?P}G|imX8(n>HMv((au6N>7{M&94;!KqL@F8qq'
    'A80%;;>(&`+iODl|49I|oA8+&0B$`u8JZf*1A+cL#g+^~P^D%yz}@vjvlr=0uw8W3rMZ`Z)U9pn{YcqR%XgoMrBRHEuA{>X!'
    'N~oTkUci{uclL;wD+{C+MS(t%BX+qph-h)MqI4fqZNE|I;+zc=l|$<gk%DBzzvTF5et$@tI0Umjk$k){8@r|ceNh<4dcrdc>'
    '>$4{d|9^%qB<g;mC#^lmA3H=k4bL37#!b$$!qw^)p$cJRoeun3%U)##!Kk#vsJW4zJl%`(v>gVSZyLEJ8Px{PDoziF8*;Dqp'
    'CV$4;^_-Dx``cthEqfJhX&F5vH?qh}R6DDo+ehWIMYH*FSjvksvN4R(Zopeu$Cq99{-TzB7PI+)vW&d-1$@>kxUO36Aji-9o'
    'jo+#e207g>lVT9rXtR)Z7SEl%PX`@G_ps5nwWexbKowgY4(}+HEp70J~IyGxWlrsNSw&WeyZp1=b&~LqDjv|BePV@pJKyD2b'
    '?S0IlRLqqUjWUCxg8I`D5om)E?5|GW$&Xew>ovh5gd?ruEw%j~=nSdFT)+<p#qLHD>#Ft&RW{)Y78K!?NfjHwVOZMlO=pn1V'
    '&d8AJBodO^|t0-xH=f9DQz`rFR++2q*aOq#Idh@!(~(M#in#n$XyzvE^dr!<)Jj@%AfDD33xVvs(W=g6U55N~EU3$yojEVg}'
    'LnyE-+EC&kpL;O~J)=WKzo$NFH6L1vEB}>~_pwM77>F0~F(w2T5jMrGTt=jpkX|jr~B}1AcMZM^i&!4j&c4ANZY;0=1n7{4X'
    '*;Dpe!@aPr1zOJN<xN_u6=t8`YSA*<G|91YI$xstSq<GjDxWEYrrdAcIm~d-cxp5Cr*3SdHj(?N7)TfP+2V+Aqe$7oI2GRtO'
    'o`cmEn~@F5d3bcf#4*yX&;e&=BX!Y?4iM!d^R?|GQ8EvKGVLYO|(|z<Zx6uS>f5(J2Yes%SS7X@OI_eS%@Y*K2SFoIE{2z+e'
    'cg0acbfn_Lw+k(04LOE44Mp&%qqE6|YmH{{1*5!K**N#>wnkZSOx^OHX^b%27{eIZevn@q!+%m$}8Vn4<Zq73ww8TJXAk*||'
    'ur3fh{Q@(1`T7!>t1sK4!8pX~+?T^yCqZ10kfcP>i;6*MK+O>zBG9gTVTBFN&e${^?K0RO4q(;eEj@rGOlv_KZq*yip5S$mY'
    'Kqi@G&mc;{q0sBn*1SyAm1{O)Xhj!+Av-I;N>wo!^Yd$Ly`c@U>UmPmpldw7I)Gm7E^D8HI<t(4oP%nEzJA2AL_4+d<XOzth'
    'jiXz%m!s65X&J57pYbKCpViRqqw?8$fB#5W%0{tBMh~q_&Cv{N&M^`&Y1!A`-+y>vpK))@5reV=7G*nI>tKIsYLgtn@22Xr8'
    'G5XL#1$&crgbhAkH+S+dO8?rXP;?bQ+Z}m_V?726`qYVyR6O7d=$&RjLlVpeiqJ8FKv4-%S?;xvt>U0Bcg|#yu(6%bn81Aq_'
    '&gi!0%6yD%8IprzChCeKsqvEUSwq>)%M9O(|k>b9NRfK6}Go#yVrL;#U?K8)>|PR(N@Tx;(XY(q~iA`OIP2+b<Fuepl^*^qG'
    'v@%XOcX^Pb*GOJyrQs}1p4S{tpTRLHzrB=aZ@)Gm^>>s#|#J73l8Gwl-?4)_~4K(18hsF(Wm^Tk`H?~*N8?W=Dk97FS5>M!U'
    'S-zJBC(evlG(X<fjXZcLb`4p=tXHTt44z>r>X@25rth6OgRr*ZJ=n$W&XEk*DSnAJ0Q)Zv_&=h~pPEi~f-JT6^54dP~Gkb}e'
    'l^ta4%uV^T4F`Mjlv;w{O(mgXKbiH9xI$SsX@!3WWAs_-rp!!_{xy|8OWog9Pu8()98!E1l8-&q$3d=s7S2!4K>@#?s91iAI'
    'xet!cpvhofqxbCodnNU=sD1Qrhh+9N$@)QY`NCu4{*uNlQm17H~01`8aaNo(R$+;%fdtbY1wVoP@nbGPSViL-7Ry9wOzkz^t'
    'VM(e>O-jQxARFjr{ZGp~+&aEo<kX$@G{DpKna#)LBEHi+kw9ai9Hdi5hS2?v^_awo*Tly~sya2Q8WVza^jL4A`X4^iMEDF7q'
    'lMrrBVp5&e8g257aZqNiPTkG7SiJT2R|E}G;Q*%{)q4Bvr^o3+mJS)DBPX=hK}XB&;#vqSwf*Hcrs#nIAQpx&xww0J`vyG%t'
    'ttMU3QG-dW#4NYgKJGh>DCP3|p^%?(;E~?G8ZvqEn@|4#bOg*WgK6CeP@fp!SV!S>Rk3IaG;L*RPO|)+9WN#=ZD=ZrymrrRv'
    ')ALaj1rEp}f@k5}^oD49baa8b!hP0fUZxs-C!szIo`YFxw{B9S{{1*5!LRJI64^*v9WtNUZFTaYffG}lRX<5&{n<gUuyP-h1'
    '^y27a4ocq2L_3x&$1U}=eLSbpE2HI(Y((qrh-v`{<iadR(!aVJw|~=zfatpQ`!R_`(=B8(l{`aA%^*3!+hLlT&+H%G#vOF`K'
    'w006|x$5wv&YzeD>&3q!E}=@FGf|DK+oBK>GyNZGP<MFDzFk*Xrj>lKxJfL(M(fR@^cg;NSHX-e}tt;xqZag;mNq!)Jyi&K&'
    '*hDf={Ww-I}&pJbIiUn{&r`lM%cJ@+**$W*km8n4enQ)Zv>=M5;GQJU$%m|&l!u2PNSGY83*J?oa7F)Pex+?#4RBlum8+h<C'
    'j7mv`srcJbXK>iBlxKCsw*Mo%SBmZ{LXGK$iNL_MHq?fjR$d&juS`7Eu0?~v)-$|Iy^m9<NPy35}7WD5&<OEOpjJsXr-Vd8q'
    'QK|5+dfF--Q>{$6c>k$31zFW_*M)r6Ag9il*L!&I0QZtbwQKDOpFMe%AfIL1?e=o%A+yV7vU7z;jkC~ZPZMbtOS!CBNp-lIO'
    'd`#0)wZ|V?G+Z;3~y?7@@9qhB2i#34!-T|{IlBm!nE0Q(wdsH%DK3cQsZjOR(8d^Ppfq~<c@95M(&zX%$pY5)dm~8-5}EK_7'
    'qXn)-0=JYMdsEJxioDHD%dtQTuHF?K|(k?!@7<^=N!%wJUuf%k9BWAaa`I$GYiowG{`?m)3={O|G%oQ-WKimA7$64Pk0@HRU'
    'KLRsZ~HCR?^|H|3P;A=}OtEwUe-J#C-m_UvHJFsbEjPUS>dDy+ebHdWY_RJ5}ix_uOW$(D&`A4}OPKcUsxY*o4jPU+o1Ir~I'
    '~Jw<+r^p6&M|6P8gFx!jd4n(S5Ih8jXU3J+Z-%b8%T9p=Y?IZFbrSKOd+is2_J>``0+2QwVUsKkH#c5W*lE<^LCM`T4<yOi$'
    ')Xu_r>18NiV1vCPoj-*<{U*DScbM_GDJ{5@;Q0zW2NtKL*j{k-{fL<0NuS9P;V(nGVB8<${$|xHuO?YFPyQNMtIEB<KCq-ty'
    's^}J|6)E{T2+14z}?&KueUaoEZ%?0{bPAawelqQm#0b$$3FW-_JCup%7rCQd0|z_6Zzuy6As-<?yIZ2p4^UeywlXk;AWuiii'
    '~$s*yX>sZ}Te4S}M7dEDr(TF0z%}&sObD+tH#=|0q`}>&wb2Tli&JR6e^b`o;%7bKi&WZhX$;aW%NU0^^UGA~aNfGuK1-_v3'
    't@`Bv^LKC61FhD}fAKfUbAm6llgC3mTsJ80y-dX{_Ns}usaIhs>8tSV`hA)8Ws)EC`WU!Uo-iLocrXRki>tyeW{zj{`(F)^@'
    'tKliT^?a7m+XOkPsVXTY}|HTtbJ{#qsq^qBvu~0|<8kiX6+0tGPf6`W0uRMF%8mG_Pv!BOn#Z~iJ*>>LB&o5dk-*!)T=e>KB'
    'xA|QDm&2X9-~Or2T)WWy_Kv!~#rw9q<#YF+U)5)|lS`l4Q@%f+4J`E;u87a<Q?75<XW`$E^L@7cbX5ARb>-P#N(?sEpwFkhQ'
    'kA>Inp#o<s%>ewr@JqIQ8yf2Ql{nR`F(O%OVmZ<{CxdfpH=<EySu$9JF?}jl;oE1Ako36(r4<ErK;R&)n`1x<Dv`(Z!eYPt~'
    'TV}|0{Qt4{WW3Wt;n{T3y}s3ggkkeU=x<d#m0^pzKRt_w%xU{h8<0r?Fj-f!du-twhS}Ti9?5m3ft4)n^#5jr0;Z9(|jI#6D'
    'ZB)?%<{^OI_s^697C5>`vedM-zBxn5-<dq~}IRGrkPb(9sQEsD-(xs$E))zz~c*3BwD<I$hbo=KmnPvjW*4ZZ&CQ}yl1rCDE'
    '9E>9hq>&qQwgHHZ3xiUY$(W<U4`D<z5HhdQ1vpf5FZ)HhxVQzXeukz21j+rubp!q)+rnlt~&B_@?X3F{&9>BgGZT%UpKcx44'
    '`0Uv*`%F&WxT88}epN<j4Q!j+te5+%GH7DyX+Bdo9My_>tGCBmwM9|-ta@?2`aa96VN&tgqV6;G$=Yp2qPowX@N{R3>@$|>R'
    '_-XrkMmVytw*aldK`Oo0iVh4-KmX(L-oN2QP@9RacTLNi1g0(S<8arv)3(oci2>GZ!2HFR$4Dx-YTIOo9wePABVEOg;%ZdDD'
    '{N-EadYk^D5*d?|h0>_efh3^N(9bhK3wTNKX_s%kwB)JPC{C3VuF4y@K8mcSaoPo%Gr5^*7IQH*Tw{QaVp;u_#t$?L3z<8$R'
    'VuwCd~FXB)v-N%HFHy1r<vf%kO2&vHNQR_A&fawocS=Nn3n`|Q<l$#AI8#&a9?*=H|vyT)=yXKz=p=C;oBIQZM@YQFW<(>HP'
    'Z%uqYs$*p0t?XJyc{lTy>(7b8Aocv2ndT02otg>VCk?J#^@{E1<=UQINuF?+B@*(fhzA}Zz=a#%OZN2o_TYi=xpM`xsemT8Y'
    'oV@cX1|}O9+LM@`W4+UvjP%6R#GV{SxjZ0!cJ)4=p5FXW-S}u6>7DdhZr|=RSvmDgnXmCl)j-1%momGmxPqUHmF%4-pK_m#='
    '{{38)O}X%d!sLU`7-y}c|NNikYmd4^G%z)uVjceQNnNM_R7)Q+LPPEpPsBL=HqIzSNC(rx!(VN?&`C@K9%H-zFg!cirlWhRw'
    'iz%s~Z+qK9$7nv)+mE_CDFQT(~Cmhl*t(x`r+%{}Pkl>F$}C`SUd^tGiN`CqH-plPBMPkykdO)|b8e^7ggT&{_7UclwUH{*j'
    'z^`_C`k9}?rUu+PVxUi-F+lXpJTca5Ulo4oYIk}~x6^3!9s6rU9*C%t5UJ}teQJjSYcJC5{D+@g-F+-INUmW;1XDr#sLTODQ'
    'L%rbnhr^&Tp8HKHC+Tid?-SC-yPt4U{^hG7J-mdYBjt}5S@5zasDD`K#L5IfH|Lk;@%=+Nu&QblrJ<QELi<gssiAnEkjSq<R'
    '^JOn)vCoorKCL_>RO&%?($X{ete)ny<a|EWXZ<}Kw_M53C(|>m+C<Y-9O<3!gn=0RQ?ioS@lFjZe=XfllFvp*N7ZRE3)ai^h'
    'd%C!V_CnP{7X!F->%QXKi@#JV4o%Jd^%(w`t9PRrDyZacTSHa=kqB(8}bbJ>cy4(e9HHweA~Mb&-dkgCsakRpQr0jk}-bs_6'
    '5cVoKBW!)hFlZOq*7QQ78|+d_Jvfmy>^qN$=bBS=i^Z%o?Q6l6F38<QzA?qNJr~<KbV~{(@wrr}~U}ydbXP=Tp*4UvZi|pW^'
    's@*KIudS@aqCC&4hPl-Jb<7nhW3=Ps)~ClTp=yFLs1d|m7F^ZQG-q@7Rm29K>d$VggxCOKwv-I9d#j(ld`6j$)`sp*w-#hGE'
    '(7<+o~nT}EP8J5kWe?qwviTYsKNEa{rE+_vIlis)Mv#`%sXti3m>#~w|K2x|=tZ^=h`RBC><6d?W(o=nw`ZpdzK64d6pLQW^'
    'r3>SJ9O=PlI+GKN^KW?Cy7{T8LH$9D%nYp?FDL&Jlis)Mv#`&nl#_~+cRq!4bzsAh#Pk~1`j>l?ke=w7+MgR0mgS+b9s3phe'
    '0qA5bN$QlTo3SBkm3>k;k(K6Z}8B6?Lnl}wH1m>imwxr-Zxy{4E=nP@{Hu2Pp<KC$$2A^m!4J57jpUO@q80@o}(hA+}Uiril'
    '0wUFSXWX|63gC!Dk`mcOjBGzN7C_$2)xk^=IGV`9yl(cY5&I5kDk3|9-gQKKmZeC(`@A(}T~%6&;WM^?io%(@0Nz<?-n78GH'
    'txAwBpEK7-G2{UJU03_gR;aJ?fv_zXUS&yXI{gU{eI_zda6XYd((hU*XM!DsLpe1_`}>A`348GMHHkRE&npTTEH4?cs>;4}C'
    'P>A`348GMH859z^Y@ELrD>mBLAXYd((hV+mgd<LJvXGjk|gU{eITz^OpK7-HTGhBa24?cs>;4`F$^x!l23_e48@ELptpTTEH'
    '4?cs>;4@r*NDn@P&)_p$???|mgU{eIqz9kDXYd((hV<Yw_zXV7^@sG}Gx!WX!}W*s;4}CPK0|s)4?cs>;4`ELpTTGF8GMHH;'
    '4}CPKEw5g^x!l23_ip4j`ZL&_zXTndhi*12A{!aNDn@P&)_p$e@O3o`V0U7KwM-30Im&57tDVq75EH*>*TZlPAc#j002IN&j'
    '0}M82|u2gU<i}@ELpt0D#ZnGXMa52A=@{pTTDU0Qd|(0|3Bh@EHIAK7-Ey0Pq<A06t5!&oI9R0N|?3uaV^W-H^ioTqB=d@%b'
    'u|!vMf%@EHIAK7-Ey0N2oG*&de=wVnzg+@4fz*`zn)_?t`?ZBa_|@EcFL5N69MyAN&&p8)`$+4@KN%fpo8oj75QfAe@!gy`|'
    '4=?i+jHTu&6?+4{E$5L><&r){wQpF^VikyH~U$#tH$KNzY+9CB59TFeUw*M5L1-FFH0J!!(a|b9uhoMVyXz7GCejs9%?H`H9'
    'vs|G+HPXED*iKzhls7+-)!^In3I{vQ?s7lQQhb(PUt#KOG>D>lvoO`0t+V8=zbQB0@|g^lCgIrGudfv~_1Vq}QRwWn@tX7|c'
    'WsI|+7dnk;JW+F8rXlFTG*rOL1Z|cCiYoYU8j7hXr?IKXXbX7iQiXm6r!%(R8ybEK9epo4bez_ktpx%tj##XXMN-{(@>zGhd'
    'R?}Z<kiGq|c1BzD?v7F6t4Fsc%Sj^H55d+x|9ANO<}67H>FD{Wjm>-v7Eq&NA)NxZ!9^_zZyS?y~_JR)aEC4=FQ5OYAcT?f5'
    'x>GScc6)v7+Tn9T?5GuNSif44#m^5Q;r%mx)`E_y7@((WYxE;-KdStAWMA6m&VLFFms2KG^->a#%8W17=_W}2jCYr0n6q@`M'
    '6_W7+A-f+CeIvcQMEcpxi*nUG)ceEvZ2EcXq**Lkhuu0KFEiIZn>@!o5$XE^(8i{&qOsdZmva<Kq3ySs^q|b8pcdd?q^qJzK'
    'oIZMKEf@<F8my)>d}gBMmrG*Xv%Q~@_Hvc2*{S+$h0D3iy3dYk#SD$3TeO#>)}Jj?kw`h%pPJev#}v&^txzxO&j5hWj;hl;l'
    '}AkvJ?s-%-ZYJE?jDfUNNd6Rv;O}6L&~b4t*I%0AdP)iPLo2cNS~=LQtHn<v@_S6byk0k^~056F|kYwEU(G>H@eT}#ZAR$9{'
    'vmQ85e=mmdK|2EK3*;_V`HpEmQP{AL`&U0N^v79-7d6rs$zd^Vuj3)GkV&%^zzIsGt?8lXUi(ji%X7(r2oR6rZI!N4@N$Gki'
    '8i91?nn2Kk>SYc||xjWlCh<oCZJk6qb%uBWDMD_|09fqJXj5IRlu22)R}hx*g9+pI@h!e;<ncb}PdX|SSkQfPW`(2}{IefEj'
    '$MZQQrySck%PO-Mj@@9tbz{Oq)`mBw{?AZ>p!A>J*`OHmZ<@z~l6IMSRE`<9mdy8m}eO7-+WRP30$Wrc*tmmUos?V%j+=IiP'
    'n!Ugefr_Io;WGfPeSZxH*X5H>XnHVA5-qUL+IiVZB%g`qeco_NX%FD13#*i)yU64tvJdgvgW9uvR$#ZMiVV9wo102qHj~{XZ'
    '1$8iyH%vxxf_PbSzc)87FAP)8g-?Xw>f3+3}LCT$_@G1%|=%pzd6<6YLXRo`j+q+0O(JfRqv7=xHLVaH8o{PuhckA7JHV|jE'
    'ddPK~RPCiK*FXPZP!V9Fb<SW&3uIT$EF8&%Wt!wH0H$69C{l8}HONKJb|aFn$vN@csL&c5>-cdkTC80Kohj@EHK$D*MbW+W;'
    'B|hw9~{d!&sY3j2pE;4=Wgg?%RdBHD)DI8);GOAP55YNtD`!aUpV+HB@N8k3C+?ZU7y(7b7d&j0`y^O@=wG3a!D?v2|oF{IZ'
    '!G2Y%M#{>x1gh<~tigK^0SQesd2tES<T+C;xUzBcY3vv4;hV+)q`p|;TQDNl?(ozqy-8^94z6hTI050aUpkEBVLvi~hhV({9'
    'N7cE83f9YoL-ys}F7E5+&a~_B835p7KGXd&wX;$Xw_jpNFUzy)^YCNZG|$LZv%t@MMZKJ!bqziP09?#xx?i$PLt}CKC8qX=K'
    'I2BQFpSFbta*c{mpsUDjdD-7Irt0!aMAWn#V>MF?ftm@5<_}M(PvmTi~b3DtCSROb!eOumW_1rvJXB309?#xs$bIn#)ZH2xc'
    'w4CdXp22^KXQO=VF^06vDYWu)$N^j?4_L8{snmz{Px~`DJ-%#Md0RUt);|i${2Fjhl8x_6V`L<edRh>e>p?pB4ac(ekF^7h!'
    'X@6^Xe05?lEe<DCEimsNk3<nc~Fz-It}OY+$d7>^DBz<6}{3;+P1!Dj#f_zXS+06v4y008hAd<Fo3&)_ov0DK0YC7Qc91;_{'
    'Z3_iOW{QMiv0rCMpgU_x8@BctxfP8?@;Ipd{7JU4OzySFGpTTEWBP{s%5rF~n0X~Dzu1HvbzySFGpTTEWB`iQ-fP8?@;Ik_e'
    '79cP{KEP-2*;NS(I55DOKt8}{@Y&S}3qF4Q73Tu^0H48U-#5?o>j;4X@&P`B&%SR;KYm1DfP8?@;Ipe079cP{KEP-2*_8<k5'
    'EvjI;4}E_s)Pj}KfcHLKt8}{@Y&S}3qF4Q8D|9f0H48US0XGxV1Rsp&)~Bw6BZyaKt8}{@Yz)f3lJC}AK)|i?0e<z$BzgMkP'
    'q+~e0C-H?c{ZYzySFGpTTF}WmxdX$?NE2Db5S>0X~Dzu0&Yy@#Axx7vuwc2A^GxumFJp@&P`B&#p>XfWQFx0H48US0*e#V1R'
    'sp&)~DG5*8pZKt8}{XZkG3Acrp$7JU4OJ8~c&z9*kuagf6o3Jb309XawJJnnFJv^>Z^b&FdyExbk3y?o>Ye0C=PnN;Ajs5m_'
    '=NX#wM`oA3Ud2ak=Ti8xZzntXr@l~G}rarvxZVW$~PIcYu;DTOt!Mo#Iya<t*b7DvPF8Zh4w<1MJ-E;fe7QPQH`H>Gb;_-az'
    '`EU(<_TNbbKKmB=_2b9O4Gi8L|5e-nU<;8%gr7bCDXacxp*uuDP3l5#aKW6qU^ghCadkm=a0};J*#5S=kB4CSFLuJVSZT^U<'
    '50to=UdMQ_zXU~-r-qd0)uxag|+93%V*41$5A8|P?iMrL(JdPwt1j$v97*$=;g={Cw4a%-gJ2H^NB5n^3OcfkmLE*^8r4C&#'
    'rlRmXN?8g3svSVVpiA`VbV1S6$Gky{yr<=nUVrUwgx?xd?k(4Heph%?Mje<ezn@p~v%$=L38OpIr?~;|&WE5*S4C8Li~U>oc'
    '0U6~1G=dd#hF@K#&UqP|?v!ncWtd;5G;V!XQ+af`QS`|Rj=E-ySgCm+y14L-Y0A=vY{!-7QIkt3qd=waMGqjAlJ-RjH9<LPM'
    '437G@xORd46C;0x&@wXqmCv}y1B)l*0-cD=>U%4`)JDy7n&(6$;U(r7eKD$;mWTo+j1&O$2n&z3+2TaSzp(cTWW0H8+9m0uK'
    'Jug129|=TT@6c-XwLN_a7G|}8X(m)hrMr5KSDT`rhb!9afFnGdBU)6J<ag*z16#MEJDy7n&(6$;KQMp*KD$;mWY6Oc3lb2ZX'
    '+Ha+zUt6}nqxj|i%^UTU-d9p|Fx@LzxjUk<vq2usF*Tv6#M0CK2jS~Uu*AOzo(Zj7qul*+5){TU|J8i9{98+z0n=dWrk;G<i'
    'oERKmeazvj)u4c*BAO1Zd$t%h%$XnV5aXohfvIXhp~c^_5fAixR6TQtDB4r1c_G^mI#;Tj1f*?zM<5aPR2-G8#LosnR31_5A'
    '3L=MuxSGxFgNjPQidu2}=-DL>#pfBbm)0b01vGN<D9*-?<SqY7py)F!=3to2rDatw_G)$q%CEG(4hI#L@H-bN@q&V^O>oqIf'
    'SbCG=b6(c<1v+LHs?3CuQ_t9KOe<apt<MEa^WkjU6K&stbUFwVZquTrzip17J1=X*-7&+Dqq3mC)%bQbPX}jJFZLQQ2(Drfe'
    '@x;wV^5GBkPlL~{UH`J*;tmTwe*BMw`fNT_5i$BqZ_?C4GMlC#B|1|2jy0);%+iqhu$Iuqg783UG35PvVw0g8+&$2$)S^3{O'
    'AXIX$%kLjKMg*+e%=2g{(!%a?mBv(NS~GZBlp*setX2dQ+-w%2raGV`;G<xl&WI|)J6d5uv?mo6u0GviRpN8@j*!S*^96(G!'
    '1S>cRZIGo}H2pe_#N?*Yg?X*GM)$pV7fQ%CO*~w@eH3S*g~E;`3SkX&tABZdw6vJ*+NHR(Z84eL^xbr}f}Z6O>x^yr+*|3Oh'
    '1Ax@rt*cMXpdwGmQ*{OFG7Qp2-|`S3Fa5PZe?H87uJvUz_-2lMyQUPtc};WOXJ$jG}HEjrtGWX9*SX?4+ISdG4%QRAi75YVr'
    'OVOsy$520PvjzwQBAsuEt5h~b@BDm7%j^|Rtvxxcd9wR(4KkYRP&m#PQM;#ViFhGkm9=#<qPM_&R%JV~o<kdURc591d9}R8G'
    'p0Lgs;XPj)Lk4`lI6jzNp`Sv!xSfAImm8i%$cLXX!V^Bbj^SB^=CSwDUq|l~>a)PqgUpNi>{jR&JjF)-t`=OC>V0U}LgTH*h'
    '(6OT=MFJfxX;2YcmDBQZg>_UAKoW&AP0N~pM5vs*@^y3F@yyd3(!vZY{8Kkx6dZR<DoUZ0!(Sw+|Sn+x%4+{W1n<$^@JUnHi'
    'H^<gqSP*lfFDJKAX63e0Gt1_&Kp7ZQ--{eP-()=`R<x-mVB6nk^@nrCW-$XNLO0k)EQ+Nrb%<K6`&g|E1EORsQ3wzUjYe8<i'
    '%sym{Dj(r0rYj<|Qa&$Lb$zVPtqMP{cm@G`jQwO$m}#-=|wHfl68Z0uD_NZUYoPcpsR+TAFRCk`%>5APE@()J4Z%sx2M-xRf'
    '(qT0IGTO&-CjL1H72Y9I6p=hH12=CnXpIm04N%cwUxE!T76*<kYcM`(0C_0$Gzr?N@r_Qh8I;)e}8LRX;8}%tPv`YU8we#%T'
    ';GzY+{HV>IahF0{2acB}9U*N4?yxPi>i)fGkLR*l1>VP>zt_@dbu1V1N2{~ww)QMnh%qXU=re0z|8Z(zkM!BUyKOSCYIm9Vp'
    '}e!RHp8*AUtcR~>Tf!oSt6^xT%^}mq_@*zz1&cA(z?xHb_rp0cJj`(^}<?jY;0EF37<v2ME;2JE*uFONTd18TUu&sThIpxmB'
    '!~Yy@dEKyasGbjgvZpi~RZ1;d47~AD^5%^Ju7o5`8^5F@2EK)pn?^qBx$+%eWiLsrm3e(Nm#Z8J~?&oiMQ@YU;C{Z5dJ!rp_'
    'Wqy%3K26lockS%^Ysr!9PIZ3EuAm{&PEi{%aqT#W{^Gz}ZZI!o^Qn-P3AK*P#o6D=Lmflas${rkHW!b$#Ja>%)<w!|`V_w8|'
    'E=1|N;b0+z%8Ix~Wpl0Q*<+A7GkiK3F(mc(p?}X1ZA4E|L_TZ08?R$2-|5?6Xe?AhQ&nAvVQTf`vOCB5qYwguVj-Bx8eNAtH'
    '(g?O%3yrkGjQ1c+S5X{K+{BX)rHRk0tK+kNvw<I%X^DI9q!?*+i)uFyg;=3<@kUXJ&3Cx>zwWTDwGE84;iCf{9K4;wFPHhtx'
    '<`Q;HcYKDVAvADXXE73e75=TFR3qkZ@r*se?g1|3Jq41+2^-f_)z+-JBJyXuhJT6&Z<<J`N*uib&i@%D`Y$J*-CAV`cC*v<@'
    'x!gmb>RRu3fxeQ&@l6TUrhN!M%8V))+XhC2h#kP{?4W#o&UFd!zJ*PyLe_+WqWZXy06NMCg9j5%uxJNnH8x{4#0>u1I;4hvs'
    'g$rO$dyi{vnJ#@CoO4-{QF$ZIaF5wihX#*)7vbZcz`BOTWE(Ux_bn)s!sp4*#xXi)mhG)c|Y^aws1qfX6dgQA`WD`;zK${$G'
    'c(9T?MmRbw8Oh&OtMl;u&NnZu)&$h`bA5sqY45FXf_4R|)hWfL!f4(F9fIq+V(N3q$fA%^KpFPm$j6E7&q<br5Fw;<QLCA)B'
    'q_ug}u_AwgLPvOZpB%thss(xbrBNSGqJDa!$cNI)2&S(}dw^|_=j*Ixi4=++avNz)hF|-Nt~}Hu{c*5AHML2O(5<x%jI_*B8'
    'sRrO`DI}?t&4IRl|DPQ{;Y>4G@td0I_a~OekMKDIqIc8-Dg><&pvUPGQ?+7qy&kE1Aht^TV48knHqd{&NXuUn)r`s`Uw1%*!'
    'j=20Bz@PtUk+k>GLZFZ-H{8$B@R$&_yqU8!j9#=msa?-cn<@yL(~5Sm+%G#-l%;_=qbXo?lM$&6V&OSCX+2+)7a7kv^N}1sj'
    'J3u|?@U<Wc;wCzWFf-CEl~Ze7P!SspG#u29xZS`iiJ_{_A+5^J2)eRgwq%ba3u7Y?(*&SG2()LV6*70`D12>YstR%(>;W<Bk'
    '7mOBT<47+TVtonM@XUaR_vr~S)kN<#|{t;EDrw0k0U!y0yD_Bqx`5~NKRr;_uIG=WKM%j?K>nP6BXWckv$>40-ul2hR=rezN'
    'jukHbTI1`jcc=A-JL7ob%c^+tq4aWUJFkY%h6ZZwv-FrH(q~?#8r5gZ^q9N#q}yrDR#Ypdsor4fNe$mx+29PHy&;c1Vt);X4'
    'Ap(Q&qVV+x0p_eA^v|*%V8G>U7F9tB==2XUm3Vs#G`igkQKfkgjMc=dwXc>Ri7#EgwIYb!aR?sXZi)J(2n`+u2vLW%Rl`lBk'
    'nWrKe8QCTb1uST3&kUqRgYa32=>nkK^8hPCZ_uHN6CSH+Tn>nT`kd9`*)r5b)ug`=M-?W@aX1evR;acz#LE(O1G}gGzVA43-'
    'Gz^Mpb58UK=Uvp~ACa!gpaWG9W((5<x%&hS}1{|Fi)_NUFNcX7*Sp}j~H*tuQQ)a<mUiJJ~rTe0kHR$&!3dy25~vW&-#8Fmi'
    '3(rk9E6Rq*FtA>vwr^zW}F>QUZJx6HogwIa<`3|3$`L}3$r9V%k&w_DKTbw@Idl;dISm+!VQ%84l3fb_UFXG;g?gX0I7KpgT'
    'dg<9d3qPLBgm=}5oDWgt?{%&}vpjayrpb`3;Bix$NRt8)hT67lo1JxJbvAS7u$zspy6mv6wGHIfQc5PfQCcX)ZWGydvuYSqg'
    '&pIazM1eW?2?FKpv`|I(r5P$L+^_jv(J1FBaRpknM(V`(Y=5}w`|;xw7c#I{cFS6b)0?wP2a=J%*>=r7ZjEc&o8aN;8hy$Bn'
    'x>Mzj+0?ds>xD>A71(D(RFa&}YF;TMy&$*}}cdh;#lN)q@2)xrX=7;7xZ=j=TyVp#CComad{Yp2X$UnfY*j{=#R>o2d-=>?-'
    'ivxn-6ZrggYj!`TU+Jq)dvip^(VT*n7~m!7yoapv8?DeaCA7LV<2?Rad}vU&XG=l9MWI)CzbE^~T~kbL;<5(ji(JUV>#y@Y4'
    'MAMoEk#>8(4^qD@0`=B%ypZUELy^&g4^;?o09`!6+rQke5;pDqMhuW;?<SajTUxXTMz9sY2sX$IUp3AB{3(JS|^A|q*#(bvq'
    'GAnBK$ZGzA-Vrwkj)nch74X>wuM+i&c<?bs;_nIY;GsfDzx#XYl85rr%YPUF?S8>W3m)9Nn}7E1A3i*D(b2l@cXQq~@4|;(N'
    '8~-`KkWOk;9Xmp8FAk`z9yREiSgvbmk+;PUU$Lk;xolBZ9{LI-1{umJtBMK$Lg0D(lgXfcXFG=)Wn`_)SMrx8y^*hg@NWxD|'
    '~jbIvJ(aKbA@x%;)@dGAhpOyT%z6yI%&K&d<Hv&1<r8p*?oL#E@R^#CUt3e6qzpyBSCm#oMA{S%|J7`0Rp(nBSrsUxU8qnP0'
    '6H`n-Jj?J~!6TnnEC{URI-B7N5=%Du7sC5H5t%xY?i&kU<J(KIF8JST^J5k9-%uRi~P|N1cwFhPChCEXk~)_gcOf8n#J{bJ}'
    'H5>_u4IS;a9_Dc-ujgF3H1brsTx4j$1qK`)dSk~dQi`Fs!R{BRg*U=vjAfUt&Z$A8nAD)Z)O!v#w&PsuB$k7Aa#WDLOhV-&L'
    't3HqJv-B0G$@59{a(dP^`0V^j=2PcyR_1Mf@cv_5yhjyU=4H;e8FfDVd`|wtXHokl%QQ45Y8K=?WJNLiC8qX=KI2BQ=Cg7x*'
    'cx_?u2CUs=isvoTrBV7th7Pjrf;M2EF>S^qmuJN?VFlkgmGV(H+b0OK}O7ei6K3s=rb&vHJ@3w(mB~|%SO6**$1Cpq-y537;'
    'h+)z;RC?GyWSpoydn@QP#YO&s4vp{f%eTUKc6cs@cd>lEvzm7}A@ZSe$>uL*l3Q=h&K)bN$PMLX6A|tsCL93(epB^W8t<zmE'
    'PWg@!V}T33zGd^kOS;j`%dVp$#<@$vNi&eeepN9=xyB_1pukqrT6yPZe3i_}_|omHAr*H(!Bv=^(I`Q!b^3xG}=U%T>5%ZK-'
    '9-Mm<NQ}v6@*``d|V{^%g9b@%NY~@>wclrudGw8ID`AxJz<0t3R>(7!r-suPUEb~(5Z;lUi+W0!-obZ#AV4wYf@#xo~Y6jz;'
    'zWW?Pe+|s9ajmLm-s?nlRsHck43sz%QQ8bYr!nRON}TW+s%B31Ba1Fdz_@^KBU%gQ!*A#(2%n*9=0v0Z-S;TKd=om0Egv3S='
    'HyQB8GQEr{n)FM&b&vB%=e@-Egz!JU-%3@yDt5j-p6toL1^EG&eVK(k4_u#87j|?H|pPgkD=(_o6clD{Dw{&@EOKAoxCzIx5'
    'oFUGtP%U&`%IP!{u@DZs!mh@(VtL&oZyXIHyEjAdVr)>lY8@Ek*8XFB<jxi#&Ke_hs>2i}F%kIW*9w+=%JLkOs#dF6GHfHxH'
    '069XjIm>!Bg_=1?8{LcM)cd&v3${!_-(%QwlJH<k8IefcucqmHweFFsGW^}9aZ>Ky<4W%`A>&ZVZCnXm8R>kr~Yrw#Zl6XTq'
    '|y3ky~d-0Zr+yw56Vu}3M+RZcPN<;4uw<&Mc<kep_WoEwBo*sBIAB5ih_a!fq+PUW^daWk+A!Pl)j&|EmzKPy0r_jBpF5i<5'
    'b7}V*URQ5L^+3B5-d?AC^;Wyx`YnEZ@E!d8T*t|s;ImB3-<*7*xsGlw9(q$tX^YI)^0t|qe(AScp(}l*k$px1N0`rUZ4gaoD'
    ')(UDzI)PV-97vccH_^7%FWZe<+9z410vqGMVfS*g-1Jz5q<L6woJmM`7H1tu|B(0on6Dpo#3-8=Chx5{^NAB{r2<wuRL{w^w'
    '|U3!x?^XD9Y-zJ>>iR?sE~-5m2JGTT*K;GPRWthDfmw`|Lxb<gTKZ&$b61x!Enbh}TW<!$W1~Et!q-jd}r=m%orp`LQ(r3(;'
    'bJ<{XhXKhw5Pw8bUcTTbuY%v)Rh;$dcf2QQpajd<wJ&vdM_CGTni{g6<f#jUeH&dy&Q_zXU~`qj)AnE>s1!hFWT*FEJ%=%s4'
    'BC70b*ih+B|WyrGI%-2`uuPZ8HXT8+-@m2}$<f7O5E!T(CHT+KREw<J|=na2cct`5x{g9t^I2Gw-vM2vXEnDX2XLhK|xSCEe'
    '*1dqXYx#z5&1Z-A66muFL}$<6qpu)*2AzEymCTyY?kb`<^4Ts6XkDw`Qe!xMW#$*9G%DqlFA4LR=a|nPaOrU&D5?`alf}=?b'
    '+vT6rj|`rSfyKv0!x+S>Iiy^(->D0oI9kqiSyZW%&!5T!DnApXNeJ-=CfWUAd>dzD0Q%pM%2PwuWBWJ)~5UH;h_>M>Gfwjs?'
    'R=`-s9RZ|Gi^AQ>x&Uy+!s}sZ#4N-<BUx3bh*Sz$x|Fw%ivtEbQg$0{o&RI5JND(nR^}Ii_@i&)~DKth0m&P5NwcVNI#NKdS'
    'PdysL&rYIh6ytX=u<UHHN}qlYJarZxbyWghq0-EFP?AhORCk5YeTXlhy*_96J}olIaeShQVNeOAL-O_0x?e-|y$@ELq|wRM&'
    'Vp#|GF{VhjLnA?vt^&+V5GgnCa=1bKx+n<@a5TA|TI^na-&fs1m`YfMKx_&DxwM?~4JFY%klhGYVdE3E)=&I_o%qiNvmk^)*'
    '_VFWx2A{!aUtMPj5SsMa&W_JJ@<0>UyMC6*ehsT;SFhiHsDxy4<?fDeed4heH-)wbtiKpJ2s$X#XAhKy(^GwxIj)y1IkmUJO'
    '{Ta6tNLzV7DKt|G@x2xPHFE{e8xxhIuSnm^|JHmdI}9b%fxMil0QMcR)3Zm48)o;?`l=^GfF=SwG!;$Zm>NdSPneazS*r7MC'
    '0`tD{MP>Al$5ZSgLQ^q6pQc{6MHZa}}Sl+jbM+vtKVikFKTA;Im8&c#4Bx6YevmjL4dBYem2ZyGje>c|Ob68Y<)TnLLmWQlI'
    '%fw=y4a>%cg_xXZEPcD}M}?v<9A&&5ru(S6pW6mlPY^E$)$P52BtOOntc`RvxVtc1_ZXJ-Y*J+HZ!{{DjqKJ$4c?qGk79;Hu'
    'MygtjHlkE)yJwxkS-#1$9?O)TBDm!ef5A@Ed-DowR$#gF2vtN^wNAKY?_zXHrg3u!QEVG{t#>RQDsSnKT$c*4KmENGw?(S+H'
    'i_2%3rC;=2vd?bK=`Y@f^!t#KyL;rbwhR00*JS0<bNCECgU&8rXc2u@%GFc@^6{M<A|9A|m>G@FWEcP4yK(z0^VW+kWd!;Qr'
    'PQgu@OEe`or>+Y`)_3)`Ai0o7xLM!$;+eX@ELptoh79X?F{lAjSrJo`IFDXJMV?Ocz7>lW$DAl2l)w2?$>1I(R26=K7-CM9Z'
    'lwUcw2M`4L*a;Fih~9oDCg9gU_zF&wl&(5kiB`uC>tMvn#`|A3s89(Ao9A(Gz?Ioqc?+Pygrq|APD+9q?IfK8x<GM#_ih-(t'
    'fJd<LI=gVCA(g|9ifj^LiJNQ8VyNdCfS@Y(ml-QP}UOuaIO&)DQHeD-boEHU{DpTTF}KfkNr_a|}11>oC=&k~Zq@ELptp8@y'
    '`K0C!{Nd`F#pTTF>$Y)m^<S={&pTTFB#*L%`pTTGF*>&<+lKldo!Dj$IgU{eI_zXUS&)_ro3_gR;;4}CPJ_GO>d<LJvX8=Bf'
    '&)_ro48Ujb8GHtx!DsLpd<LJvXYd((2A{!a06v4yPNm`1=(CcuHfUX3{eATld<LJvXYg6fK1;Y?&P?ye3BK(jowc{W@9q8Gx'
    '-to$eGAtSKt6m|KDz|JoS9x1ZB*STd3vLywX3V@#*LDOlIpIKA6uXPbmQ+0)g@gGH*P$k)dohcs_OdjMs?Sdf52zBj*t%^3Z'
    'GqqU(QT#k)9}zzXyDWfu}cGX(d2g?9|yCKhcJd==UGhG3_h7YVnZ%F-E(A)t}%qTt~<UaK6tj!7pc~w?k^#w&bT9C5M0UPS@'
    '|x(rn2F{qz$ZR#)x%f2yXHs%j;@z1D^Xn*8wz{SKeuIzm2x^L=&+emOI}ZK_fptLJ^Y<l~*by77vY`iV+@qQ7qNW7SWz#4eT'
    'Tjo!HNj8;F*vs~e`L{a)A2u=p_;i~!U68v&zdY|Z-^0>MGwBcZfcl!H{->FqiZ{@~~+0gWUm+5`_{rBIy;4=Wg`98Y@znqy~'
    '1NpnE|7-ZiL*GvgbS%9<L$!bJA7SZL)9g=wZ)k<j008Iv>=OKPcK?uP`&=70abt`EfBBE4x4uPe*Rb?%3{xPWDHlEi03_Ql='
    'k#|gX?<G#<Bh+!w*FLIedDL<k{cz}Ki#ORW^XS3^rV`5kW^PGe{vO5_2fwv`fC6HqUukZaKFSk9)Z)tcqahBrHprq+b{8^_h'
    '}eD0{~o(&*Jq9#-jrOFuw+T1^|H1008hAd<Fo3&*Jh~LqqlLxOVzGd<FnG+h>>Jm($bx`~I6T@5E1Wq_+;A0RYbQ+2#1<jP!'
    'Q+-{>$8es8Gyv08R+tNQUq6_12hdbX83Y52RkT@|lV*Z)*f)xa-*g3kZ|=lJYW{BlluCEGWK7k_W48t(ekbz`jh#zvp~FK3q'
    'QdZW%7`E0&x^e1(F>&j?X>t9`y@EHIg3ZEt1FXyCpBk<#}GGOZOKmB#1>siUfryE{%hR7fPu_$B3e{85P<@#2hId{I~MiqPp'
    '0Eoh83HQr6>HV~SW0<GCEt#MHv~{Cu^2yWLl6ht2_~NH+85mY6(-EobTe+fci;o080{}$fvxNKQob+1fmGoY<-uTDXjUQLvl'
    ')QSSv@W#1QdG$){Uu+j>t%ZD|G0trGXOv|K1;Y?&PZ>!q~ytFgPPvc8_(E`ldCsccN>)S#%@&aD;0N3tv5>kuCABqz3IB~3_'
    'b$@oa3`g@yqGy{Wv@O=@rk;q1<_8{;#evzT3+0H-4H`T3G)+w({nc+7L0h^64My`s$|~Ku#)K!e;=0%w+oo;{yNy81Dq10RZ'
    '4L004Xjp8){iGx!Vu0H48U008(5J_7(ggU<i}@ELpt0D#ZnGXMa52A=@{;4=UKd<LHZ0N^wD3;+P1!Dj#f_zXS+06v4y008h'
    'Ad<Fo3&)_ov0DK0Y0RZ4L004Xjp8){iGx!Vu0H48U008(5J_7(ggU<i}@ELpt0D#ZnGXMa52A=@{;4=UKd<LHZ0N^wD3;+P1'
    '!Dj#f_zXS+06v4y008hAd<Fo3&)_ov0DK0Y0RZ4L004Xjp8){iGx!Vu0H48U008(5005s|lFyP1au|SX<g+Udau@*k?9%wpq'
    'ynD-aGiYi-$?~N0|3Bh@EHIAJ_7*2XYd&S06v4y008hAd<Fo3&)_ov;4}CP005uCX8-{B3_b$@z-RCo002G%0KjL7_8I2a00'
    '3N-`87mRfzJTAPCiSrU*IzU0DK0Y0RZ4L004ZJOrO<xdJIv#U)`+M+a-FvHSie#;B22&cut6-!297;V-$Hj9=GGf;z@5tOg{'
    '4xl}F(xb+abw7lTv_p8){Q_L+zJPWWtj>{MgaD6N)5#}_YCRxCcVl8*-XF|FR+Tp)y{z1=K?sor99XVq7jIvWjPn+1JlZg-i'
    '4vEIUK>I>mB0N}F-KC{&qD2Ax1zv*;liS+skerarMHwn!ls%ugepDh&C9|TMyy~$mhB81)Lew?NHtd{o@rO*1P)4ygA*^BJP'
    'cF`UnI%sBXEgn)4t#1>#!#2}><~sE6?^YD}7loMLFM!VgfX^cMY?MoNL*!s9v0%o9k>=SSOGKMS%^|95vJ{`q3b8@9oMqaja'
    'YGvI?b1q?^jR;xF+}S#?_uEtr`b#6g~itFy&a2f-<Q@zyUleb3N$^Yxv<SNpJnf@7ZmL;h%vGl0~0830sx<#?X!OC&S8e?vv'
    'K1v_392$T$85wY_)xmc5n7^3^hb`Ddh&k5H<2U-87mKZF$p5Gs49s$tk50t%6ui3uI}c5y3895jnIRwwdO$3fh{Q@(0o!)aR'
    'sT_zVE}>};PI#UdG1pEXI*=nhd_6RbbmdCV%BpIV{bw3n+pe(L0R2IkVDu0QLe1HYfv3{zC0_-s;evSz6*B{saN`Apv|=(Cl'
    '6COu_sb$st8d<Fn~7TISN;+^8NtP?&{9iq5K_1R~emD@6>=nXHgbJ1k|8^vcEetXnD^U~Pp=sJ~qXtLO9ySckt?l{;=J>fHb'
    'GtFl=cel(b)^>Twfibji0sx;y^w}T{IChTvY_fQiJi0?dd^W4Stv@Zh&FUdf)~w<)+m6o?rO&Li#Q)tiaC1&+4{#n3`5VP?p'
    '9MG5+XI^S>5!(l&q#n}3!ec1pB<-{dPVsm?JXYn*#gmeq3)0qKFeO<<$(&TpAHukpJmk^t{J2AnbFR@GenNvDpG1(joB=ywq'
    '|ZaEwmSL4-Q_MYPW@LCRY^ObGVhY*=d)h+NGTg_zVE}?3e%yrbTjcDC8_QvoLJ-6k)ZeNvCi;<Y<$9B2<Scu2DS3>l9KQt|p'
    'd{*<~}?P1-w)k}}?@eCTix{b>OJ$NggDAS@@68KUct|5e6sK3*QpfzJQ{$NiEs(qoKhhR!J)#-jrOFdiK~0{~oepDCl9ikdy'
    'LG+EF);^s>K!v5h3_zVDWVV@~}X&ZXuOcAM#gG2QqcE7}so}qTSliM1mCiY~r!u(L(_^2=}3^Z?A;WGfh#eAmuWzgyT+$+qp'
    '?XJz{*!>bidc70l?aEXiTkNx&fizLPEh@MpTGtSK1^~F2&w_ptjs+oyX1XR~_e%`vEt$26i=@vCt2WUzCEUY2gU2F#1^~F2&'
    'w_q2^r{By9F5&CF{C#-I+_vmnJC}(ZWN0??!{|ahtB{27xS6!m#Li<Wv;P;_43&L5<_}fo>iYm_gVUi)8zRidO1Do8hi!-xR'
    '}p$zhs$)<mm6T=^hcgUt(&1=reLiruwX$3$}(`qidA!9xw-=0RS%AzNz^|824E&qq5K$vtMFJ&nWr~%Vy1ImaTM7Hruk1E?)'
    'M*X8?eU`Aqdo+TVB#I+rl}C**9~G5aNk^d=`3=idm?Gqpd*)|{N{U*=JoBQrzmM)(W>a50~$ez7bMjrf{{g{N<vio-9l#Dm2'
    'nvLV21x6A1@QfpmyR%uFITOs<>0st;r-c<c!bGFI;U~CyVvqr3biLHE#@lF7M%c?(1@_45o;4=WgCHd?Jj7J9mU_3f}1^|H1'
    ';4=UKd<LHZ0H48U008(5J_7*2XYd&S06v4y008hA002IN&j0}M8GHr+fY0DF004Xj0D#ZnGXMa52A=@{;4}CP005uCX8-{B3'
    ';+P1!Dj#f_zXS+0KjMP82|u20|3Bh@EHIAK7-Ey0Pq=n1^|H1;4=W=Gx!Vu0H48U008(5J_7*2XYd&S06qf%z-RCo002IN&j'
    '0}M8GHr+_{M#fWRSxETqB=dagf6Rz-O1nKa&c42EcXlS(5z%p8){iGx!Vu0G|N>;4}CP005uCX8-{B3_b$@z-RCo0Pq=n1^|'
    'H1;4=UKd<LHZ0N^wD3;+P10RZ5$1p5s0YXAVQ%KRFb&k+EC`Dx)Z004Xj0D#ZnGXMa57QN3pJsHC6X%?c<Qxv|&Y|)-%yGMr'
    'HMIzl2vVqBxA;hFN13m))oZ+*7^GM1?taj=3*2Lkn2`U#ov?0VInZnm>`_)IoJOu*e78aU3S~<pV6BEnu835ocpZ%b;L%Kz*'
    'cJVA%#Njg!b&BylGG!gG)6DHImRf3~+f^<cJNxyuatjO1WTcf>q_@*zy)CP*(_Nb)th3~<zgbhCDhv*HTY(VPdSiX32|fb=K'
    '0EHSa+}R4jE~*zR(@UH*;$(r*)GEFazD<}?7~Vp$1ah4R!gH|V~83n=!0+_`uBG$#3=3TQ<|5hx}~P*b=>3_P+E4(K|6ka$B'
    '=wsS*9$*7(dyzh(TH;+Q@>>0D#Yq`OIQAXNcZ_?=avJPV(=PBeGr6Xm6KRvQ)baQtdf*iR80_z^aLA*ZbVmlfAcIP_(}www4'
    'TOjuf-cZ&k{;Df2`Jlf`L`G-oX`6^V@HK%r@pnyu;VGY2gccG5Vf_{ls+4)_cJ`0QkPvqo5QMA6~07z-2{tft6zNhvoNIJQ#'
    'l!ah64E)m-|SE!u|#-_%orh>Mnru>1lDcYQL9+hxKM*HL*&8a0^)7a+j0a?`&F8j>GMc*to?I1OY0se!}0D#ZJeb(RKUo0wS'
    'ws*<L6<j-Wy;+g%lJ;_yi+`P}UD#*m*d?ORMrhe9+&k-m><U`pg!|JAdd9a|hI)!AvcchSPfc-@25J{WeAYufB3ntZ7Cr+2K'
    '8xV9H2JvUchw&FM5=StOMQ{;;-bm=Hz7Vd$1V|l)=pd>Rzb8ZZtiZGQ>^Wx$;c9QinTz!RcTqBbC$Q0R}|4oP0=T^7x~y{Z^'
    '&bpKC7Y6#XVg02A=@{BKyqkb~{oJec6p1pE=A1JB>uPi-$Z}v+Og)F07Pu>=MyuHsT#*9nc#gn)m6Drnm%pNZTgf0ezAi6zy'
    '^G_n=uAxK7T)_VcZ<&*~3}4D2&8%qus{@EHK$^!l?w4!Q!1ejhg_9@0T=WV=}XbhyAeQtTp?a<*L}`Yg?E=N8d&yKD|MH9PH'
    'T!qn($%8^YE6^cQ{O^2&lc6Lj%*^5Mt(`2!8OM|JxE^Ky=7H!T(Zl5T&=kQ-4d<Fn~7KU9?EYg~qv&ze*P1=f2vy0hfGf5Lk'
    'yGW&+Z5NDp0svtACVU0}fX@H`@ELpt0D#XD=QBBmG_`SXs9rw0N80$Iuz$D$J_7(;*k=jwOAP55YNtD`!aUpV+T`hk1|}O9+'
    'J#|Zpn1~@p8)_a=Cg$OC5H5RC&t_Rl>WP}36Z{Q6y;t~u`EQ_5PSvzxR}op;+GiGTQc|Qb3Tp=tCvH<gKYOOcPCkd&j0`y^I'
    '1at5<_~Uqoe9{jRosG8``{_gRQu)pF6^>!)E}1i}@@eeu*KyEYGUXBRlR+_Xtt5z|VX|y_}wP4L$<^T+C+)@k>nY4}HdsVqq'
    'AS<ykY&UYl`{;Tq)`Am`vS0Ki4tHxuBO7}7I}KEtwE^iQP9X+5~rp^;}P+DI2K``|MGz{Px)5WmEb-sHsM{2QK^XntyHPzdM'
    'hzy?ncIWjY}ZiLSO02lLFLi`d-JXk!!<KAz|!SS+3h|MME$4#kgD@1=<0Ki4dn~CsCY~@>wcLD%hR{dF$$2<K1p8)_a$!9-c'
    'JURdX<I&+W004Xjp8){iGx!Vu_zXS+0KjMP82|u2gU<i}@ELpt0D#W`0Pq=n1^|H1;4=UKd<LHZ0N^tK0DK0Y0RZ4L_zVC5p'
    'TTDU0Qd|(0|3Bh008(5J_7*2XYd&S06v4y008hA002IN&j0}M8GHr+fY0DF004Xjp8)`$!Dj#f_zXS+0KjMP82|u2gU<i}@E'
    'HIAK7-Ey0Pq=n1^|H1;4=WgH}10}gB%9n8u{#sgB%6`KD#vj@1z2s0dSpsmX}oEGXMa52A=@{;4=UKd<LHZ0N^wD3;+P1!Dj'
    '#f_zXS+06v4y008hAd<Fo3&)_ovKyrLm_FN@&*^9MDWo!RZo<4g1yeu!TQu!bHE^Re@1_1bWd{(KAw7e6t?D>~RWwfBGji@^'
    '>?@yvf;Xcz=!)E}1Z^vhMDl0$G>&ljv%F6D%%8u?18IHA-9r-NqC9mu-z&<-#+0r3b-)UjTwRB6-wLB{8E{o(d%&!3eNNWAr'
    'YYxF$=<^}nncMf#Ze`wE3W?8VsPg&29Q!P|a)B1)>ghnooiDUY|KezEZTnaNr}+%?IRXH_g3tCkI0Vbf>!8=+KI`6oyY{btQ'
    'pig0BVPUa1HbD9Jy$oT7mv!|GXTIh;<I=BtmDhh9{ux}&t4x;i}YD=WrwUk3$WVqW@usBOE1c3{gnDM_zVE>6@12estl~Pba'
    'VMJ+-H@vna4g0St)(C?O!X)o2Iv~U%!5ITI&FO1_1b4K6^yd{NlLJ@}9RypM|Vc+BZAs^PLy`t~(u-G5O5sQ89TxD6eb1UHU'
    '4sMTi1zu|~beEHXSj24VBmz-It}sC{;4jRFfNea5iQLRPB%HD1u4cNXY>C=gqGX4Tpvi)mi<*|J+-we4r!X^S=7)FaAyWAT!'
    'j;WGfhc|I%Sy8JSwKEJHv(Va(?{Nhd?Kj`aZFEw5gvNBIu{YY-s(NdPDZyc4+GHkXn8nD?|T&B)OgD}-wL~5hkRW2Mm`}MVo'
    '&(fRRwJFNh6*Mk7_X3Z_9GNX`Zl_6D>WxCw)Th8_0KjKS9q$x5jv6Gl48+#AiJvr4zZj*ReM<9k)V3vkmb1*=K*kMn)2xF{F'
    '*?2SGR^NZ%*YNS);byx+53x#&j5hWz9F9lnjX`f;<K$KLz*MS?DJbK(r10Veu(OnZ9kLA+dndAqe)>)7tQoCbz>v7iQMoR0P'
    'xv2<g*o#L(7WKrf750c~pNkMe|cD)T?YeMD5hr?sxM`*RpSq#@Kd_k$?$40{}kzhI}?JZfZU&=o#N8M~Khf^!N9x@tKpB$z<'
    'byb>@J#$<5Vi#evc7S+oZL0H1xEK5H@x4>`qJpx!DMd#FDxyUnU>Ya!YYX?`N3ou<+T*k@uUK<)4u0Pxwj>9Z9&q-~QJAo?U'
    '1XD{&UK!vhx>aJAS9Ic5A?l3YhUo_K!5k3O|K0B31k0Oo0jDi=j`>fc`)n93Lt4OumM4`P%m>OM8IWiclu*$_E)!}N=YshT&'
    'V(w`xmlm|uW!t&SZ4OPL{}}-A+3D`tfBVk+uRC%0Y&~|LU5v-$)C8Xa0H2-io?ZTX`!=t#tfi7W$?^~Y?jl>s{cP3lv>h$_^'
    'pA3tvc9aWvV~ukCEaHOOMM3T3;_7-Y@d~F=e_;>qNVa}_jGsOyGMDO&*gtP+^PHRpX$uD3*B$;sOww2Z@XJQcmJ7mpJBWc0N'
    '{L|<puKIsy7lS`;yoFyzF0p=6UsLY!_spc4t#7k@ET$HrzsGUL|}60Qd%dc4t5Dtt?3{%uR3RRsPx0F;k`vH2>$q^tK$LSvj'
    'M~Oj+N;1K76{S%0Q<`7dhr$c6z?J~ZSIqOgCs0zLx(#No4+1;uBtTk`I(sn*_BzJ9H=UbehdLNPYkXJtMPWqk{;TH{gb3G$h'
    'tcDj?>FsCN=iujddz0=t)3=0Fzn^yP?01%_k$|^fHAE`d$DbLtvf3D@V>?-X5Eg$k8?JHAgd~V4r)7DF$z2#>K@>%c1czd6G'
    'vL$`C<WMHpSQesd2tES<#OAY^nLl5%vbrl}dGd4jKY8-)7kOnfYJJ(eFK=Hf4V`6wdZ+KG>mSK!xBvXo{UI?vTQc{lPo&RGK'
    'C7oWO}K}JurI=A0Dy0Id_W{dM@KV)KC}7eJEuoPUq5%TU5C#A0N<C-vOKFkPta#%5!wENUiO)F4L$<^d|y5jqR+Tdtd}<_O^'
    '9`iYm}$so`cT-0N<C-jH1u5Y}VTYyf$In%eHK!i<f=y835q>^4a9X;`|#SdZza0I4Wyg>tE*i97kq`){XEP0N^_-Zx)Zpz|3'
    's7^PC%8ZN~RU5hA6otq}cb0RZ1${TaqP0RXOu&whZ<0039SXBdwT0D#ZnGXUT-_zVC5pTTDU0Qd|(0|3Bh@EHIAJ_7*2XYd&'
    'S06v4y008hAd<Fo3&)_ov;4}CP005uCX8-{B3_b$@z-RCo002G%0KjMP82|u2gU<i}@ELpt0D#W`0Pq=n1^|H1;4=UKd<LHZ'
    '0N^wD3;_5HJ_7*2XYd&S06v4y008hAd<Fo3&j0}M8GHr+fY0DF004Xjp8){iGx!Vu_zXS+0KjLl`Yg#HhXJ@oKD*)|hXH`kE'
    '{*?6D)1Qq*U4x9Z&HEJ008hAd<Fo3&j0}M8GHr+fY0DF004Xjp8){iGx!Vu_zXS+0KjMP82|u2gU<i}@ELpt0D#W`0PtC&eT'
    'Mlp0038Iehtj$2mrV&pC#EZ@EHIAK7-Ey0Pq<A06t5e&kEdch90K~(d(^IUQc*)lt=sENPpAWdo1vNP~JA_&4AAUfX_5CT*J'
    'fd*-@*>?NKl%z-Pr96d;;N6@yf(ELfrf`A`?2L-L>Fv*j`6ZOfDep8)`$shC!Xt<n><ns(Io%DM#jY?9t&6nV*|`mDawr1@-'
    '&_il0tVSMavw+c~HC(`OI!d!1O)mth$O{vYUY>{4H0iOW?!hJSQQ>IjVy|A>oohBiy^+py8FSoR}o0XT1?IvNVH?mjixo9Y?'
    'HaE@KY{n*cZHio$?W~X+HD}dzDoaGMtFv5)LT9J#9G~R`0<145O(|mPBii23eb#R_@MCYlcNlQ-%i?kx7o%i;OkV=DIZiY!j'
    '5H6Q0RX~$mVHPj<;l#xk9Mu>h()4}EYZ#-!GmUgxkR*StfK*uy}ziwrIF>5vrM}*ZeX3vQ~x0Un|IKTpGMhF2P`IG^BwN}ul'
    'sDDS!t91my=hDDciqmbp*8X<{=*fzuA%_iVl}WCq3>w*fy+f86MM`Wtu*j*QpRb0{|TNnU%KGC$@CaOfT6HpUiXQ$llwr*!F'
    '#CgEVd&rry+zjnpP`ANj10Ukq`vaGAzytb?>tTVpB`8Owpf>|MX(W}TP~*fN&<1!wxq!rl|2f>xxM%4t#vuj(^l8{|T8t*Ds'
    'U-X))~(aU%5sD?g>$22Gg$SJ0%7(N349QT=pg`wbD_U)0ZV{c+*G*!@q5DR3HFXi(-a*PB_M?RaP`KcA^Wt|iWeoq_M!;Nk3'
    '9+0(yi;qI29PCd`ZIa_mpJn)oOSC;oqU^J&pwDEfb&!R*;dj*@_(bZ?!rJ52abED4`b9rI=G4vb835q8&(e2Espm2WyiINvm'
    '2`ySGY*#)$*lXVI54_B`~SCh?mvlS>%U&#%_tggJxs?aCmawu5i&@OIihUEL_1;xp^sm&rKM*)sH3*DKeTc0$%%MFoOZn61@'
    '9;9_g_8lswxzF>~8Tk+WmPFxzs9H)~c$<b$QoP<oj%DWMrgW)rr!bAE#JbiX4iUgzof+lSk}d9uJt{R;urSKg?fHadgz!skJ'
    'vJVr}ka>MlOZRCY?;&YzJvp5@;YJ_7)JX*?iCTV0JqAvY!Tu?wG793Hwnr+dX?G;fJhguB<W6w32ighuq0en+0q7RYVRkfZ$'
    'Iw9C{j7RjqK4HbXcXB7z^C_NogzhH>_%+jjQ#^eBMs+0!;vZ>>YtitVz5FHl7X8?dN`mE%=v`2sGHf56+K2y5&k30G8Dp9&t'
    'aNpXgG0$g}s~jShZOrpoh$yo`4$*xq#{(RDGK8%7Yx4tKL7!O;iMlzCwlz@ebnDedaCfkcU+KGi<t{l^>UM}Kw^P0_3$wdcI'
    'NYUr-X=fhbQi&A0KjMGU1<IQM|suw+bi96#Ss=(hA{hmCPh^qzpOM>DeXu#l$CcA#hzdnrz<*9bi_U~+1+e6lTUtKMQ5<R67'
    '!t^0FP(BQ!aA9dzQK|e-i-klzrBpP@`gFYf&A11^~c(bodMa@SXZhiQ6^%BC=O5$aCMhyRLR*vJpN50NmPVieLN_Q-Puz`=x'
    ';VbZv|MJfM)6JCZ}6>oJ+1ZZ+oHb--r;fZO>@^UGKu@W=3t{Zc@F!*jEtsC==f_{<_-Hm(aXI02sl0B+~AbH51B>W%$UKz?g'
    'hH8;&?BSY-X@FXwtn1as$0JrnmxnFd{6F2rt0r|z_@zM*QO+;cDuZWItm|Pk@0|4C4XF0zl4mN6T?3V)aE01htBIiDnv2Uwl'
    'nDcXN!)E}1+xaZ#mvYm@%#Hn0(D*~txMRulnRQnLd11A-75EGQaNF@s%`d`ua$~;~ke^XRb?a8mXT|^EnW0O<zEdJbqwpC3;'
    'C4P!{i0{Fw5D(Dmjd#epGzgDcu|eS$x2+<*C%EU+(Jw*O{9(R835pRK2!a|VwukPZtRyr>VuYP+0eAQ-Mpkmkt^Vn`4qMLYY'
    '|Ti0Jv>?Q}v58;OD2C`lYb;E#^A`0Pd^*?1ASy{Q#c<0Pe|WKVUvO008sR;WGdLd<LHZ0N^wD3;_5HJ_7*2XYd&S06v4y008'
    'hAd<Fo3&j0}M8GHr+fY0DF004Xjp8){iGXMa52A=@{;4}CP005uCX8-{B3_b$@z-Ise_zXS+0KjMP82|u2gU<i}@EHIAK7-E'
    'y0Pq=n1^|H1;4=UKd<LHZ0H48U008(5J_7*2XYd&S06v4y008hA002IN&j0}M8GHr+fY0DF0Kg;n*#m<!48V8fvu_-nVF2K>'
    'd*i<!6!;7Pv^Vdsy$PQI0N^wD3;+P10RZ4L_zVC5pTTDU0Qd|(0|3Bh@EHK`8GHr+fY0DF004Xjp8)_K)@T1{8=a1M^<sXrR'
    '5%tkKa|+bT8bq)JsPYK!<((}835o3_^fz_=#0oC=GIHaB25JCG_R(ZGBUv_#;6TG0{}b$pY_v@OIH(gidJuN;|_JXLX`44Wl'
    'E4niYhwI(r4a&6K}AGLRKLhUSns-g!O^|0FTaRtK?H(tW$ZC-LNDDF(WsGXwIqU=P^nV?Uaj9mgv;SZ`X)+jabhS0Pxs+mLa'
    'R?o|x#8KC^6-)6z*R4zt$Yq{E4F7TAJyg*=r<2X^O4Mn6Wg#z`86&j0|A&1d`M5YY^cN}q`hDi!DbXTmhRaz;`1S(k`WS0l~'
    'I+MHd!RbInq0D#Bkvjl~O=)THlMM5UbDdPc(&v<)^tne8C;F0>wOGjZ>EYD|V+GthUn}L}w*91-Ed{%LI=<=NI6_3%pB~Fn7'
    'eCCcshU7>>+veb>yM7W2BHzlm5jjo~DHYZT_w98?%onLOn;+ma0N}IF5kBDofaBn~&ve}Tuh^=a`~N9p&-qLQPI<phe!EJPt'
    '}Vc45jn(g<`G>q^69Rh#Dd7T^7mlo$R&noM^*_<7pX={!e;=$XP?E`9c-@>!s#wjeuUoXR%=AY&R`cOSlm_o!vZt=eI~^!9)'
    'FD}$Y;^=7+3V9&z#;Gj`-j&YYqF#<(IXq!5`L8&~(XX5$YGSM`S8L-4S+wIAA*WS%tT~7(N34KDz_H9$x!bpN*O(cwj;LEY8'
    ')g3G(RTbeP?&JrDi}o*kbYHs<@RjpAZwf;t=NgIGGr(4j-~nLd&AqkaYee0CS~C!7WQjM+2h`^-bL#Xf$k1%Ff?rEAP5tNA{'
    'w$!?jbEgcQhkZ_g=ANTMnK3k1b2<=S(;IqH!|D#7}J~Tt`^L-Yfjl>Eq32m^nk@gaa<E%c<XWW+;qMDh+47G~jdgh2@d=;N%'
    '|Jn%$p8)`$J)F;mMGYNjK5G>3$umTWk&%)93!iQ9+mVudpH0*HrU)OTvz6BDW>=VIRiEu2ZyVt=0N}H~&1dnp7;P#(8>5)#f'
    'IO|VSXttcgQZIFN5$cuwa5|5Z*TH+EABySBw814O6X%bpCx^iDu>SifY1IepD_ns#b>TFI!f_s9ut(!a?e;U_``R?Yk4Ft`O'
    'HZ?!dZSwQ=)X6vdMFwi73rsd=mip>~kS#k)baA727*y+(wOe$f3NM;s{q!9G><U>NB(3?RN5KYh@gWBVe&|00=+(95NQ9Mh*'
    'Tj`2ude5*nh!j4*n)n-g4a4%Ddew^zFDGF9((2wkK6JbVTKe0JrW^pT;|6>;~D_y~t)M3=S#avs5E*EBD?5u5K^4Hf7!%y$9'
    '+Je<$WqBdJ&4TdbD)FXpit#YepeQGE!U(86KCAvgO##C}>6s}G93;^(meO8(^%?=Ik*mav0Ar__7#Awi`cun=$0k``Wy$*I+'
    '@o6P|1^{@hKI?K%t}A1TQ4xs<Q(Ec43Z}-K=RVW(%uasck<%ylE$|rt;IaB_X@1Pa{@O@S3G;>ss}ZX@fAVmqRP$LeRS5CH-'
    '@2++=kCyFVP(j`7g788?ee*HWU>)H0|4Bxy~(}*>qg<57GlY{=FqnL9P@!(dvlN5o+}<JFL+UUT6%Xr)3q)3b9RZjBSn(B#U'
    'qQ*t;T%24)_cJa8sXkz87MWeHK_;)7IS(KI>R8=d+o9VLYfTV$XE0+~Ih@@Z2mna-}a7pZTME7SYIU-@ys^3;=LbpBeXJ(@F'
    'MO<xyA*gH0|jtyYQl#NI~2C>*<^fAF$sfvwn%=MH_gW{s*Z6rWY5%Gqb(NnQgo1)l)`Zs0RliPDD^XszW&WzkM<{Y2w%8xIT'
    '^IU3eoq9iL}`$4<7L!ZUt@zM*Q#e9N&7Uljsdm26i0NirElQDepuL1nlJDKnFCCVdPnMlrO_GO*)*)aReu??RA0B-5Cp$`|)'
    '7&>w9KI8cZ#vP01v%z#Sd9vmVaujdd3Va3tczpBGzgQg<QQf*#^I5IK;n;64x9^mQ(I|Wd0C-wHo1aT1r?^&_I9Z9S{b*cSn'
    '_iko8{snmz|-=XuuRK=0IOVrLmivo;en!de=Xu^0RT_UXCjLEP5^*!#AiRiX8?e2#Ald~4gi49;4=W=Gx!Vu0H48U008(5J_'
    '7*2XYd&S06qf%z-RCo002IN&j0}M8GHr+fY0DF0N^wD3;+P1!Dj#f_zXS+0KjMP82|u20|3Bh@EHIAK7-Ey0Pq=n1^|H1008'
    'hAd<Fo3&)_ov0DK0Y0RZ4L_zVE}3_b$@z-RCo002IN&j0}M8GHr+fX@H`@ELpt0D#ZnGXMa52A=@{;4}CP0Qd|(0|3Bhh5GD'
    ')!5IeNJM!5#4$d$D@Y%ib-wz6W2Eg~^v;X^`z-Ise_zXS+0KjJe0Qd|(0|3Bh@EHIAK7-Ey0Pq=n1^|2pp8){iGx!Vu0H48U'
    '008(5J_7*2X8-{B?5=%=^)&zh-^%(LSkDmvfc0tNGXMa51^|H1;4=UKe0Dvb`6EpCXLg<6EdBiVxFfCb835o)pZyn$Wyo86$'
    'pxOx$d_d?w^=2h%#nywh}uY`u~45a$^nA8&+NKR<)8na2o1w$0Dvof_JcC^ID5$joizGoS*%fwd}>ub7$%Ao?z527X%WI63R'
    'y*|*TW9=mIz1x&vvg-@tMvO_SXoj*Tgk4uU^y!`kj}2X7`5!oM!Uce-6tOYba=f&j5hWtZir6igP8H`n~Kkqt`0z-eR4%Rg;'
    'borCs4pJwJQ<P3Jz#p8gN9k!7D5yTc(zo?ncCewXsr87{ukX926VR)n%dr#|t4JYI^6wlg|ir%vfJ-3&{1-`++sQE|L3oSCz'
    'u|Ag~>wsexALx<?1HU5xO1ka974jbV!0KR*l>5C3eOLIyv?GdffsGX+8JUOkb8BIDh8?2bsauH?G?Bsm5bQ*TiBKvGOn>ot{'
    '&;8;$;GHM<ZR$*GJYLb>9IiY%uscsOdgK0PdbdWblHZb6edeLn+J2hV?{Dk6Xh<w)ouzBXHF-XBmIxo$BD-k!=TVAQ9;Iu{C'
    '#&!o0N=gOrj}?#<dhJl3F91%>N1<U%xTC^p`3K0G*<PV!j;E|4o^1cvzghA$-RE|nY~Jw&(?E(5i8^~ZIH8z4t?$VD}DBUWW'
    '>`byU<q2&T3+fiIZcUm{5Hdp|B{YJuybknXI|!^dynkB~PBug6o+hn&JG$gqOw|X)lpD&g$Va0KRvh9nij0<diT^F44_3pV|'
    'Mov+v^*<j6@UK~B+5GcKAJV)NW*UOJ71*k_GP`-hat`K9RWNGC=p)Wx;D&-9;3IW@}fN|BW%#g#B|c%m26s?Ub_eI@(MMWcr'
    '+LU(#J!q_i-X3cJPg}L*ti%r}veYPQYD1pxa`0m@Ae%dI?DM9*7w&cR}VZ*nzmMO|fC&3Br^xj2@e4iEXl3n_2=Q!AQn#uV^'
    'cY0hTVic5bzu>cq!$X(nbg$TPvb1_^7hEm$9jHEQr9Uh~^g-yhPbnmK_v%bT#j4K|;c&Q(68hMM&ngc0tVNCx+M58tXa88E&'
    'YTj4Y1)!tpSkF4%0k(>bLkAzlxddwD~^sDJ1^RsqB|nkXT@ik%1%1>nOLHrb&DKd@tFvm5*>HyQ^!`vNwV0!Py36i&%`A6uk'
    'G+CM3hczg>dZA869grlbE+Do4oLu@SX4u3HS^E_)G+7DW?QuntT1(XZj-w>h@_cCmm6lVvj79iXj$F`od?7te?$LHg$aAGsi'
    'yfJR&~pGlyFVU=wD)&m=0{4!Na5U+Jopty-tMh&%iPojm3$YTQbkMnz|^y;A*zTcWS=w^zFDqSkHZT{!T=<O{g<@EHK#`TPL'
    '4TPI4~tPo8JwSJFc2q!DY;jYO^M+kje&{HHW7N~Wq?vO^25gu-n(0BRDU9JniRCNVdQu6Kf=R38njLuQA2=ko)08f7Yrsc!h'
    '%19OFZvp@?A00je06v4y008jWz4=U;+hq1d)Yhk6KG%*+Ho|8BfLr@aoja+Dr8qq87lr$!fc$iAi~T&BkeEACh7)v)M;4)5j'
    'rn#R@EHK$c0SYmqKZYt<~vtIh5My|{D$XdLs9u+Pw|;Qx@QrM>p~1pz-It}+xaZ#7ey>3heqMrEZi>z<hN#xsxK6uRi?^0+w'
    'dfZmZab_0Kn~hrujt`i(`|UoTrrq`=x;V;_-Oth0kI>!P!PRGS{Al&j0|o^O@!sRV<z)zudPJ?3V)aE01htA~~Pgmvu7RVb0'
    'I74W9u3Zs#-AFPd0d<uYR#bHRQoX#62++_7jr8%!sYCu`1NTuvZ>&j0|o9p99G(Zpii;iYO%OAGc(0r?q4RJU%`d{*mlIQHA'
    'i?K>r6Gzy;q0B+|q)i0V@ig;ABb43*Fmjd#epGzgDgcwSkti;uRG_I^oFHNM4@EHK$c0SYmqKPH272EL??w3O9gO+JI5Mbqn'
    'G}Qls;^OYRqIQ2R;%NZ@w{35#e$m7toI$y)MxlNwtbL35P5^-W>OXtn`A$E;X8?eE^4SlVj}8F9e02B>005uCX8-{B3_b$@K'
    '7-Ey0Pq=n1^|H1;4=UKd<LHZ0N^tK0DK0Y0RZ4L_zVC5pTTDU0Qd|50H48U008(5J_7*2XYd&S06v4y008hA002IN&j0}M8G'
    'Hr+fY0DF004Xj0D#ZnGXMa52A=@{;4}CP005uCX8^!w@EHIAK7-Ey0Pq=n1^|H1;4=UKd<Fo3&)_ov0DK0Y0RZ4L_zVE>$bI'
    '&};0y!s9r+9Z0Km;KJSar}>p^+={Hh<6hd;i5Jtz;}A431<K_M!8P#*sH9@;PP8GHtx!DsLpd<LJvXYd((2A{!a@ELptpTTG'
    'F8GHtx!DsLpd<LJvXYd((2A{!a@ELptpTTGF8GHtx!DsLpd<LJvXYd((2A^G*hS)&vrEP28(7P3d&%Wlf`d?J?xBa^PvVQyD'
    '%FCC({8C?C-K0F`e@aV+&%S^;5{ZO8m$%hye#pK2uZYC;gniaA9)Dx|(hj|;t+!hX--6E?#%Cr6>kPJL+ouW5b@%484oaQ-Y'
    ';(@gN8|9>*L>Eb%`AJ7x9yidU)IyAsy3q6)z!Zfy}ax*Eg3%h0<B8HPF&h%q-5^p4@z?Q$@=Ws98s3OWUC*Kj^6fe%zpzuvm'
    'MYG(LW7?^l24oj<?>Y&+2;Lyy@lFy&dq`b$s@ssp$j#*3{F})bzT#>DB93vO3mNf8n$2pVjqeS@zjQV$Um?{Gx{)*YjG6uIF'
    'X_>w5U?FFso}drz|_yFVN-31RZuonaIEtisz~toqF5bQ(oTSGcW6?jH7)KP8_H(oS=kZJ^B7J2==}R%Yw4wG7&x^$t8Q`>~_'
    'NHrP>C)<;_%j7(}Cd{)*n*!R;D_1Pe+q^_^Q7N?osh6}|syy;C+w72daebzw-$24QG(b`RX_N{YeHR?C6g7wfJXY^v_BtwTy'
    ')$b^;ezrtSznreH&(0H9X;mgKW?#MdlMd<MTwB}T|D*z^`RrTgD?VEmVuzedvfvz|i&AG~rldZR^=tJryVY7+wa#TYtJB5lF'
    'uPg%xYp15qR&#)r#!#SX3nw$WxceKr9G~*Etfr~oea_2XX<xsa1tN+PcwXgThG7jv&XvL#T#0X)v%EK%;33V()*N_Tbl3DXS'
    'N1I-A2}SL!W))>s5ZqXGgEN3RYeHihjH7v)B9Yw*UPv%1hjQ$;p3w;7|QZzo<LYuP?8xpMC4)`4yjSg~sTx!dW7GG|E0Z^tG'
    'F4HBO<t_GW98o17EW?xERYAB{Y+<NK0*4oK}gvpp}foqc3!r5l!M*|tN^pVL`O^WpLH7TRcTQG9mP+tESu&-&=?mwooo$9L`'
    'aCj0p?US}Jn$rjtWVraCZW0?k8?z4Voo8LP;r55<CP@lc$SFip&IHG@j;<MjQsYm+kJn@z6Kg+V(s+VYWag%<nr}Ss~&%Se?'
    'F$diuxSlzp8TQ$<>_5xqq{TiP85yx8D4E!x;RtOcR%q!7`D~w>mFJdZ=8!Tht?{yPuCgtV?Kyoc<LBn*w8nKc>9crQ*&EtgN'
    'OI-vN&3uS8|5nIxY~bqu9)-#^q<Ypc<&l~R=CetPfgkFp4Z%dyzH|k+O1}v<t0j=?H_N~S1;1L-+ue;<>y8RzI&hj;dGP=Yj'
    '(3MOtb8>5$Q87IAhLddVWgK6l<-0h!XtN|Ac(DKyQ@i-IIZi(*u^)+p@RRtNLuCtZX^oXK$s?7T&&nJNQI>#`MvG>a#q>+`r'
    'G3siPqSpWVo3FKLnAeCo66UwWj^@)DKt%~$lti(mOuFJ3jlXP@ss6T(dieeA+#Ngt)k^L!Se5q+iK(MpSzC7#YF<g*Ss9&Gv'
    'Flh4jF&$&nGvd^*|EyqVcUGiBAEkFOUqxWh0Y;dlxBTjL{0L^vO<tawWE!J^=K1;Ge>0s+_d=^#$gd)}}N}|eMqrPxQT0c`*'
    'bDLFp!A1pKpZ<th2w%kVwX<<mc$0=_GjbE3z1XJg>R)}vu+Q=m)p(6x>Gv0_^#3SZX#Gs@o0#ga6r#j#)*k+f&O0_ebY+T|-'
    'z>dmc^3I5r>+R_GTBQne~TqLJsPaIIH?k={fk)@;ImRLxMZHsM3m-=FML+H%Ao++M(#t)W@+fU*NZ<Q13kJTpPuKhU2=KI__'
    'rZ%@r`{}_U44!({p7rl>K=8iO<q|#I?6eJ}aA)2l%F7pM51vkCS<DcqpRJZ5ZBc{n~je+-H4RKGaOJq2Yk2BTq3r$eF$Vw-o'
    '5JIv!1BsSP$Xchng=S`4<1hFkgUKpg{VzoH~UG^oCa(C}vpYmI7Z)@N?uvqfS_%~RXg&c;>YO&Xot{d|3&)pK8dz0#jw|LWz'
    '7mreZUMKwR=(qxnxZ^=unR+3-J-Cp(7SLb%Vp3h2`WZcr0N!V##s1JXkcvkL{xbnEysr;JdIYO+8xxef-L#|8TV#>(iBIm_P'
    'mFyqOze(%2@mZzYp*qIjUg@@rS~vSy&)am3?keSPp<AaMt0&mS;T*yd@HwtsA6%5ba7pGbzd>Gn+t*OXBW7>zGmg|4Xn9ulV'
    '{h;CmX@;TEw(aS%k#447Ot12p7*tIgj!3p@*|U&=Dxn>vVwi~l`uW^ufoa2*&O3L=ku4yjr-5~2K!_vt*t}4<y<i`ptj?_>S'
    'tSY(qS;%YCgiH!*w{rwB&U88%_OYVGQ*1U10WFIgZF`nxJW~InQTWh>^o<^!CeZlONe<CEi9Eb@X%CDZj1%XS>%}kk724p!%'
    'hqKB4o3{ak%$^;QG|<(I;nL}^#JQ-6_U>h~7rvwNKHbk%P$L@86{2a1=3DCKRG56)chRjao$&?xumr?gXN4Qd-MM`+25war^'
    '|4ZrMVOgej)$d#RwKjiS%I+iKytyrhpTtNnDq^P3Pte({J_I{a}=itQK#@QEtTDp&<eY;56G11M=7v)};kQbV8_4l`xvd>KY'
    'ojNtxtytJYA=$i8FJ9iu((e?WeoM{-*0!^3h0ykDZ5Mj4U05$J(wokAVxQe`zSGshQo{7|FOl>6EZ=9^S<d-PJ#R+7VeQ^xo'
    'wxPY{bvt8-)Vfj#c-ECll7cg{)@M@M{TYHr7jfY7C|>fyXBvZP@d1U5Th|l5$%+7i-Puds7C&=?4q?ZI(3RReq5){Yxyi-wJ'
    '!5n37#FF95(WoCMl_#;T-qve5O*lzp1(KrkV{-S}o5dnYgOI_LzN^lBHmwBeN{T75Ole3%*+CLsdrqR>`N;#dyOf5n6n)4%3'
    'wG8a~@U_RD)SS9Wo(mramoLS|{tE65PdIr*MYPpU@-7sbUUzuuEseNwuQ$7hR~()qQ05>~FpnrKA?==hL4Mi~^vwHYPYtvtk'
    'yp;MpGE?%Py3p?e*->=G<py=?lRA_t6kj2GE7$@tkeYP-pr#_QmdY3Md+<kVQd`jiHv#j|{J8yO#RGufNl~3uD^VuEbccss0'
    'xYe{mKGOy{HJ?>QY1C1Z=QAzDXp9!DE99v>K6H4pIiKzRJW5f%L;aTYHGQVgR(X`JF`umRmu|GRdT6z_pMRTm8gU$)mF9;xM'
    'QN<+Jzv6FQj{i)bC20)8RdpKCUYmPI4ttPoD05Mr`cA=#Xdsa@JWQ$I)y1-bj|iAt+k0<*=asA&6Cejl2?!>8C*0`uAWqrS('
    'L74Ypt1Mhy3eN{z>UR9-sMW=&V1_XEWJaox{ZOAYI-3P6>9aJvy*EPcnM#;x*D)Ta@-3v(%-TU}}lWvr^lupSt@`_jTKQy4('
    '8f=JU}%+um%wbcty9*+nu@dG0K0KGV*dF0-l2oQC{b%pZKlKHKJ=<+CFl-yR{&XMgEG(?X2K_)3XUmrM2uZRUJ7CcOM}a;)Q'
    '<>3TkUKQgjKZH=^-NE~PNW8|0lghjbhV=!_B$Cw}9l;EC}cFtT&n&-Q=`!V}$pSY{N=#-2X{b#x0t93Hx_Hk%FGs}pEOA%V@'
    'lwHwZt3ONE8Q-I$s$AJ=KFjr=ofo7q4X>Q#PO52UmxGHOYX2GE7oU{w<MEk2b$VQ*_-tPBS%eN&hRcn#A*yIy4R&jkorkMr*'
    'DhWoZ};-{Aqr?FIG}y!`Cd*MegB?X>4SJ|K9ga3mo5?QKD$Wfx@hh!Yd*`Jx7q)=v+v^*<bcm|KI0x%-RW@=mtZhR5pHw-#b'
    '>z?BUzS;&k}h)8{u*t6Ne{yF?~&+sr_e-w83X;q(puxUxP!UQf&cU_)H0J;@jQDIlRv$NuT*1v(J_&$elg3ue<PBF8J!aA2*'
    '?O04p0liO^c7on!a)#y7eDeT|&CvWrurcz@xu^MaIhy>7m#m6IB$SX=6n&n}hjBl1~@?^eZU3;eSpiUaXYipoo_Lh;#%^x3>'
    '@-rKc{SEjXdyE7tBfZE>l(?*fDm$mp{b-R0OHm~dbvG`0cKDk7+`|MKxS?(;K`%FD=VfwJ)+gi&M!Do3slQ*GtiyWOiK#*de'
    '`Dw;osroDt4u{*c5F@ReD~^sDJF}O4#!W!qK|wyNINY-qIYP>pN_km^_)q60pDn8c)HG$9rT$#fFimsJ`6Kq3kM_FSxcMf`w'
    '9#r-9&*7~=RWh&QNJrNrf&EoLTjCz2O0Zye6}*w+P;@H<;rf1Vx9vo+$oB<^9wRC)8(4r`&>Dx3*<Iu*k{{WuS4sq%P-wW<g'
    '==nQ~Ioi_FdELGmlm0rs+#Qt2jJ#c~19=wTt%(pZ#NvI&*u8d7fSx&yw>|`s~sra+S|6&T?D+d2`X(l!dZ$;)(byR`=B;^|_'
    '_*Ha>H3FRScp*ppq@QKiept@=!2)<TSO<vhf_mFdeqv+vXXVnIF=z7vikNT@y&lbp?t^(voLa^EN|mFAL+JVkc3aG$+=dDRT'
    'eYw&BKJ`*D{m}j;`==c|pC=a>dtBY~=u#9a|_5Ept7H?}i+csXqXB%2Ti&l27GdfCf;d(hbLzh>O-AZtgT|KEh<v6p!K8q38'
    'dw8c$O1Chdg(E{<S2c}0WwY8fG8K}Eol_C6WfzC1{e}5VZI{bSg)hk!E*&0mYP;k!5jZ6}?#x}hSNM!a5ted$@m0Iab=1S+Y'
    'x%6BqowXf(t3L{pIy2{uJT##ENec?oj3gv1$F!RkvP}$nQdSo7wuIS`<y&%ElMcIfQ;m57*Hk(^bXYB%4egOK0eudMbc=UjU'
    '(S$1`79C4TlZs)hME>u7G?t1zbuTQI$)rpPAhfy%u6*;lLt`n-@uF4b(c_dihbgca7U3^p&p4MBd-N&)*LY8J(m&n0x`ZUin'
    'fv<PhlOp>?Obh|~1>;Y~u{7W5QdB-Q#oGQ$FWcJl81=D%Ouz-Q@#eI_jafKm{8Cl`+LpaoyaL&ybEbq8CEwGEdewAAA?U&Cj'
    '`E-fRq?D+E*t5U9w?)-uj#?D}uEMw)QwgyagH{Ub%Mu)P~C#74E&oU!JsVm}J9r2MiS$p&)C%G!R*)`2!in005)zI~Q=5Q-R'
    '6E6OvTH4)N%9lcgC+N2*S8K7`sRq08<>~jC&M#h>Ca(;WTh+3Re=BkGacO(ia(b29d9C=fA5W%cHs_w-z-Q?~=LcwEdij^g`'
    'F)m4Zj@Wqvn<o{&Ktk3;?k-q&}Y57lcOIsnb<xWdM7VwY)yMHFwRSBY)?(?H5eMwu{Ac#<ox)@LVZ@(*T<%6X;1|9PeUC`vc'
    'aYZwQfGfac;^MLx+JMn+JK<7DLBYN3*Tj&}{3Ko~;|`Xs|u>e5baR(K$*MJ;wP?3Wxmj?p<|LeNPhy$?_Bc4v}r*I9oNG_Ek'
    '@A`A3<gq}SIs_3+#J8~E%yneW6tGmF}6jWrmuh*CKkXH`aRJ?m3Lai!bNddR(lT^tu{DmgR?*XE-;zR&yYfFI(Mytqb3^RpH'
    'iJlp)NteIEZP$Fk-eH}ll`!#ctn*Q9@+`(_3r=P-nr@DQ)22g{l8qH@7106~=thY|;MDCS}&&<^sSUBTR!}uFR!=}Nu%QK+*'
    '3iMfOa{ObRZFfPbe|@wyFLM=apl&l3ePc__j!ILd>kJKRoYb=MX0(@|2lqz%_*aUjM(6n#`#3(iHSo|rvwT=v8L1MF+Gq9q)'
    '$jiJwWsOb>&4gA?_XB${vsdcbf?$vepgqnU48xTg__>8`R;YkAFqFh&%Wrh(yVEAXn4o2+vF<qq7q^-8uV!)UXC4}g~C;%MX'
    '!ThR(x9dw0vgUFPlug?P#7HTo^2yX(`)@%160!?ckKUD(#!(VEnn7-n$VW?EN@6|0I0YyPU5Y#b+HGZx&))Gm4IPNS$zE^Ky'
    'fxuBkyol50=<bsY;l*K@oupY_g52igwQ)@06S&B?s>X1vc3jY^M=tGn=TB!8v&8$(^%(94se<_9nz{jWZ&&Q`xu|B*obpVhB'
    '_ssH!y)tk9xY*%GP?ZvLvBIWcRHr#4cbrXE{1)p`fC)bsb-KgNHmZr2)KM$tH)JC0dZb;~f8;&ypkL;w~w>&MMm1UnzDibn)'
    'eEzX)@QrP5p=?uKf%e%?DcKhNX-9o4(|dVk?xd}(`APU}FrKd(#b-&bl5H81|5O{GN+oW4DyF<>-nJPwxVLSyp^x1ne+u#0o'
    '0$B`wPABUGt8!^8gf4Cm^G|5C>~qm!GH^&aq6z&O;p(*KKqN$UYu0FlP$^BmBroarr%$^TB=tkn*VEcabHf+Y+6!erlj}q1o'
    'r)#^`Ct|K3kd}GqJxm(o@2`A;Rj)XF7lKa7K22MR{I&F>#;I2Y>6TTAh1RK6`#rHp$Cs+mgwJy|U){zJX<1Qc0XmE$qvNXS1'
    '^0nVR0q0|9$%x+meYfth^OC_c+1lgWd+jN!s(yeQhn7HiD5!IE2(y0i7p@@M0P`D}nIU8CHz%=xT=eKyX1vb|Y59}h^kq+}A'
    'Sb7uTgpUKZp-GR@PI32Su!i~t{&anxv>`@(=Y`nMoFE78`XjsAdec5L{tBTKl>#2UhrrLhj^xJRB=w;74r7FfI`$JieLrL%9'
    'q-~z1erG<ri{mRazubwtr~DK_Io6HB$I-1z&b3@nr_V7Tko7b<n!Cqs&lQiATb`w-rFZNzQ@4C94NnhqOV%+lYQ9^a^(Gacj'
    'rW%Qv{&|QYsxl0u8dyxjw@9$HrYq{R!x^aOaD}Mr~PNQKEBVHr#YRk8pUU6r9GIo<@wCe&^O9WzLacr&aqoEhGwp1#iE7ztY'
    'O<`+iJe>S=}zbAK>nO?vERdsU7`OYj2dQo6RsVCB3%8|HL5YGh4dlpL@6VnXYZIpD)kE+z}U|bvYE=<vHW4G2gD^e(t|Z`Dv'
    'qJh3EGLpVc?L+I^||jF&uPpZ&gF-E*jn1N3~TetDuSq47sgb-k7@efExD-I34k=J*QDPdjn<m7n6X&i5QK!afTuu4zNJ!e<='
    '|3h$OO%sA68j0crPoNwpK9oIiiLm#@!MbT2+$4gL|_JV_3rFZ7DLz}H{w?p;WK-n9vdChN?^&WO8KAS0PIZ*}%)_TiqKdR}{'
    'XH$b^Z|=}%w?Dqm4n@w#ZHB&HO*M+o#>eFt<0SuI6h$YB%~}Q*dJPLx&Fq=J1;ZPz)NOX~2MQby===C_z+juo`OGl5wGi!XS'
    'l&o=7;H1kiqQVK%=N%{T}NtT!N$*q!R1)Tpy3VI3+MQ^T9}&ZyRFZL=VrN6ME-p>s}bhGInl^{C4&?9bN^k+Pa6#@JipJoXK'
    'Cs8-&k3%n`C?PkJta=#kYU0u3u97%ijO_?l)ziv;OzZ#TRP&OS$a!?|;7ja5p}?o8v1qKkdZbSAL4mjC--^B>SxLNQ=CWBo~'
    ')ftHl0BB9SN&j@{8econn2R&2*}w>~p&MW;CCwo_fiduWV9)w=J>XU~?G7sh$@ALTzgB|i?%@PBi9TlRceiQxEgW@Bnx9q63'
    'jSoldzZyDeQ>b$b&9r^4Ij_>npkBx6_Nu^2E)Wvy)AVb~c#>Y{9y_sr}I+6Q~F0Tz549g5Zjc>7P3@xe6!CS?jZT-)J!*qFw'
    'b*=ffK3lU!)fanOCAU8=!W>TIPTkM_cPT$@G_3Ia9>e^A`#ioI<R?$uedXsWQQFXf)>>{<7VVgFH{!5d{>UXG7mJi+xzQQ4-'
    '*Nw7XWS$MXD7nJA<ll5tD%wD9j;INK=T9c_4sZX@ZZp9xa0W&sd(YP#q8Qv?AGgT$K&zRe4o{%T_Vc;z4r9|+<%wy(?-Jz&+'
    'qa2>~4<l2KmVo_W=0`WB6jujo<nZ;~mz$u&fcz?ZhIyj?OZN@P?+pC7<2F@!isAbq!Bz{^l1bk8EWk7e3Q3@>0ped_Oq0@8|'
    'lwl%F;lR(O7o*JpQge1+$yoVW+bPYivqTy)+&%=oSQ!_k^m%<=4lkx{Y4>n!(AeM>&OgX8<o=A(a+sBy=V^O-I#yIq2DIS=5'
    'zuFt&uw9&A_^LxBLyPM-HI6w8oJxG3kLp+Kp7?~CmQ90#a#JO!2jeb);yZ!OOXXnia5!J0*b3PkU{=<cRr$mfK@8|lwl%F;l'
    'R(O7o*JpQgd<EyHp123d?{Dx~O|dE16&F5k=Z=kt&<9=s!1FEn><*3(KFcvbmr8Q&b|`VO66Zy{l8FS5uS_pZq>cA;eO}5hH'
    'yT!Oevj8@cXND&=9fEh_n+V2;4{z0%<7g?=#w*(X_F}5h|ewPz9paC!STUo=UAp?#mvfMR8CPLhpISmsi@swdtcXQetx;pu!'
    '8e@#O=*HIle;k%bmCf$nS4xZ<c$9<(NllmruqhSNgh2#5dL6y#4XPXL<cE4}5(_?{&V@Bj`VSg5~+h`_Ih5d;EXGkD&kT*2f'
    '2*UGT#LU!OmG<34+e<@v~ccGH2>r{c3)A0K@7t<FdP`+X+91HU}A{2sf{1bhac!Dq-1K7-HTGx!WXgU{eI_zZr5&)_ro3_gQ'
    'j;4}CPK7-GYAAAO%!DsLp@`KOdGx!WXgU{eI_zXUSU*I$N3_gR;;4}CPK7-HTGvo)K!DsLpd<LJvXYd((2EV{(@ELptpTRHi'
    '8GHtx!Dq-1K7-HTGx!Yo!DsLpd<LJvXYd((2A{z%@ELptpTTGF8GHtx!DsLp@`KOdGx!WXgU{eI_zXUSU*I$N3_gR;;4}CPK'
    '7-HTGvo)K!DsLpd<LJvXYd((2A{!a@ELptpTRHi8GHtx!Dq-1K7-HTGx!Yo!DsLpd<LJvXYd((2A{z%@ELptpTTGF8GHtx!D'
    'sLp@`KOdGx!WXgU{fzJMaqt0DL3-e;(C~mj'
)
