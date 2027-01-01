# SPDX-License-Identifier: BSD-2-Clause
"""The world for ?risk: its territories, and a picture of the board.

Outlines are from Natural Earth (public domain), stretched so Europe is readable.
risk.py draws the picture by giving each territory a color. Don't edit the data
at the bottom by hand."""

# Continent -> extra armies each turn for holding all of it
CONTINENTS = {
    "North America": 5,
    "South America": 2,
    "Europe": 5,
    "Africa": 3,
    "Asia": 7,
    "Oceania": 2,
}

# Name -> (continent, where its number goes on the board, neighbours). The order
# matches the picture. Changing neighbours here changes the rules, not the picture.
TERRITORIES = {
    "Alaska": (
        "North America", (84, 118),
        ["Far East", "Western Canada"],
    ),
    "Western Canada": (
        "North America", (197, 150),
        ["Alaska", "Eastern Canada", "Eastern US", "Western US"],
    ),
    "Eastern Canada": (
        "North America", (345, 196),
        ["Eastern US", "Greenland", "Western Canada"],
    ),
    "Greenland": (
        "North America", (438, 70),
        ["British Isles", "Eastern Canada"],
    ),
    "Western US": (
        "North America", (222, 280),
        ["Central America", "Eastern US", "Western Canada"],
    ),
    "Eastern US": (
        "North America", (303, 300),
        ["Central America", "Eastern Canada", "Western Canada", "Western US"],
    ),
    "Central America": (
        "North America", (254, 389),
        ["Andes", "Eastern US", "Western US"],
    ),
    "Andes": (
        "South America", (338, 520),
        ["Amazon", "Brazil", "Central America", "Patagonia"],
    ),
    "Amazon": (
        "South America", (392, 480),
        ["Andes", "Brazil"],
    ),
    "Brazil": (
        "South America", (420, 555),
        ["Amazon", "Andes", "Patagonia", "West Africa"],
    ),
    "Patagonia": (
        "South America", (376, 612),
        ["Andes", "Brazil"],
    ),
    "British Isles": (
        "Europe", (541, 206),
        ["Greenland", "Scandinavia", "Western Europe"],
    ),
    "Scandinavia": (
        "Europe", (612, 122),
        ["British Isles", "Central Europe", "Eastern Europe"],
    ),
    "Western Europe": (
        "Europe", (560, 254),
        ["British Isles", "Central Europe", "North Africa", "Southern Europe"],
    ),
    "Central Europe": (
        "Europe", (613, 210),
        ["Eastern Europe", "Scandinavia", "Southern Europe", "Western Europe"],
    ),
    "Southern Europe": (
        "Europe", (642, 268),
        ["Central Europe", "Eastern Europe", "Middle East", "North Africa",
        "Western Europe"],
    ),
    "Eastern Europe": (
        "Europe", (716, 180),
        ["Central Asia", "Central Europe", "Middle East", "Scandinavia", "Siberia",
        "Southern Europe"],
    ),
    "North Africa": (
        "Africa", (570, 362),
        ["Egypt", "Southern Europe", "West Africa", "Western Europe"],
    ),
    "Egypt": (
        "Africa", (680, 385),
        ["East Africa", "Middle East", "North Africa", "West Africa"],
    ),
    "West Africa": (
        "Africa", (589, 424),
        ["Brazil", "Congo", "East Africa", "Egypt", "North Africa"],
    ),
    "East Africa": (
        "Africa", (702, 455),
        ["Congo", "Egypt", "Middle East", "Southern Africa", "West Africa"],
    ),
    "Congo": (
        "Africa", (637, 500),
        ["East Africa", "Southern Africa", "West Africa"],
    ),
    "Southern Africa": (
        "Africa", (652, 575),
        ["Congo", "East Africa"],
    ),
    "Middle East": (
        "Asia", (738, 330),
        ["Central Asia", "East Africa", "Eastern Europe", "Egypt", "India",
        "Southern Europe"],
    ),
    "Central Asia": (
        "Asia", (811, 258),
        ["China", "Eastern Europe", "India", "Middle East", "Siberia"],
    ),
    "Siberia": (
        "Asia", (878, 130),
        ["Central Asia", "China", "Eastern Europe", "Far East", "Mongolia"],
    ),
    "Far East": (
        "Asia", (1070, 150),
        ["Alaska", "China", "Japan", "Mongolia", "Siberia"],
    ),
    "Mongolia": (
        "Asia", (950, 236),
        ["China", "Far East", "Siberia"],
    ),
    "China": (
        "Asia", (945, 325),
        ["Central Asia", "Far East", "India", "Japan", "Mongolia", "Siberia",
        "Southeast Asia"],
    ),
    "India": (
        "Asia", (858, 378),
        ["Central Asia", "China", "Middle East", "Southeast Asia"],
    ),
    "Southeast Asia": (
        "Asia", (937, 394),
        ["China", "India", "Indonesia"],
    ),
    "Japan": (
        "Asia", (1085, 315),
        ["China", "Far East"],
    ),
    "Indonesia": (
        "Oceania", (990, 475),
        ["New Guinea", "Southeast Asia", "Western Australia"],
    ),
    "New Guinea": (
        "Oceania", (1100, 504),
        ["Eastern Australia", "Indonesia"],
    ),
    "Western Australia": (
        "Oceania", (1028, 582),
        ["Eastern Australia", "Indonesia"],
    ),
    "Eastern Australia": (
        "Oceania", (1102, 582),
        ["New Guinea", "Western Australia"],
    ),
}

WIDTH, HEIGHT = 1270, 720
SHADES = 5  # each region has this many shades, from its color to ink

# Digits for army counts: one string per row, 0 (clear) to 5 (solid)
DIGITS = [
    ["00133200", "02555530", "05511551", "15400452", "25400353", "25400353", "25400352", "15500452", "04543540", "01455410", "00011000"],
    ["00122100", "03555200", "02245200", "00035200", "00035200", "00035200", "00035200", "00035200", "02355431", "03555552", "00000000"],
    ["01333200", "05555530", "03103550", "00001550", "00002540", "00025510", "00255100", "02551000", "05544440", "05555551", "00000000"],
    ["02333200", "04555530", "02102550", "00001540", "00335510", "00355520", "00001550", "00000551", "14334550", "15555410", "00110000"],
    ["00002210", "00035520", "00155520", "00443520", "02513520", "15303520", "25324532", "25555553", "11114531", "00003520", "00000000"],
    ["02222220", "04555540", "04522210", "04522100", "04555520", "03223550", "00000551", "00000551", "05334550", "04555410", "00011000"],
    ["00023320", "01455550", "03530010", "05501100", "15555530", "15532551", "15510352", "05510352", "03532551", "00455520", "00011000"],
    ["12222221", "15555551", "02222550", "00003530", "00005510", "00025400", "00045200", "00154000", "00353000", "00551000", "00000000"],
    ["00233200", "04555540", "05510551", "05500551", "02554520", "02544530", "15500451", "15400452", "05532551", "02555520", "00011000"],
    ["00233100", "03555520", "15501550", "25400551", "25401552", "04545552", "01343451", "00000550", "03224530", "04555300", "00110000"],
]

# One byte per pixel, compressed: region number * SHADES + shade
PIXELS = (
    'c-rip3tt>nw)WY3BcRaQ-A;lhi2@$S^CgaE1e}DK1Si4J9g}#*%$E>QzyX}@b^;2mi8Jr`Gl^d!`sLoW_O5&Fs@hextGcS$Y'
    'ep{3B{%r<tlP6DCQO(xVZww76DCZUFk!-k2@@tvm@r|&gb5QSOqeiX!h{JECQO(xVZww76DCZUFk!-k2@@tvm@r|&gb5QSOq'
    'eiX!h{JECQO(xVZww76DCZUFk!-k2@@tvm@r|&gb5QSOqkFgga(7yVg7PVm@qMZLFX?<#yq2jd?rkoC`@yafZF0Ov5*GS@@p'
    '~s^Uhzq@Vn@^V8~~}gbDqyL%g-y?UpyhYfUFSZxLaGFjGo953IA}cS&K$XTpRDt<Y-=y1kY%EEFRCNP6V`E@g1?8St4fVIp('
    '?fXg)$P_*@0&S(Pp6nJF6O9tdw;G3uBU(SRH6IqIP43gQV&8ytd!w6E31e>t%i_Xt;QAp-9GVdZY&@*AeMA}w`DBd++(-@HD'
    'GMh)D|1s|iNK37p_QC}$&(Vw7pl6t8!h{L+K-^_3-l-7J>h^+|!&#GHd*b4}w~PnnxolGJck{#t@Oj=*HvhCHOqh`OD>T#2N'
    '^6<uWAJ&qm|kqgGF~7qGMjfuSM2>le`B7Re_azMOh|&Y3V>eACQjB$U0SinEZ&7!Xu^aE6W%?qHiePkw%%eM<hD%AkzkwRVk'
    'y-7olH$$oHto+rN=<coTZ6!$MCHA;x=z6Fl}irbbbZ$cw_eBh2M=TpsjmuNBF8;(<Joh=;-k9@ZjL!@W_DAL^%PFbF*6H9t`'
    'HSbs>)rpp2M!IKFqjzMb5CLHNt>c01iJt>&K}k#~6TcP9XRM+ST*3XgU`*zq;8mX^F0zkVqlG4XzPp$eNC)}}HOdwKA4V0Cq'
    'sS?kKWixpjnjtG2d^A5yjw|Y`Hh&%^;X7I>F(bOxXY1?9U&-TJdkvDpo2N*)ctw1betgPT`%O8C30e=NzRp;+esJt#m9nua0'
    '=*Oy;-%F8axM!la)Z_I*h|;<jG2L7`N_~eC4`BB}d@O4wA0WlT-e!kYbyyMfZWQ+ZesE;=s7=(2dMz6@IFCHi^tRL?J)Xp_u'
    'G-5dLf@^dBr(q-pYwsbm;&WIR_$^o{3Z|O*!%mT;hu^5P_KzS4C4FBW+M}PrH$xu+^w!~S+^qG09RK&ND(0Rh<>SA{ja`A>;'
    'd--_DmG^b*INv;5F_g#hAoKucXmrSxv93ZydJjNn@82B;Il;R?h9j28qU=p`M9cIwZETgLBC_Z3Yl`O!ljYwXjj;xaHYRk=1'
    '2&S;uJj_{X{Z>LiiHy(2yWaD-vT_)Mgw-rVfmT%*y5h9B0W@(8|`?2D3ECIh1@>y^2JM%A&mY8sS*;-0jvalqi`@zH@Z#%IW'
    '9A{F&s;W5kM2SUS@fDMO(d8pT9GJ$t-<TER!*2C$l8uON+f@i)arR3ua8W!?kQG?N=L;pOB0iOx=qLYO^i+v6LT}K+T7;_D4'
    'M>bD&uT85X@H|qlTuqhSzJPk4ybfT(X@N5l{H3D<GstHmM~chC1|P>BX;`n#QKz~Wn7LD~^|jjK7pj238y)q4_^WX(3?|IBh'
    '&A70^4!EJX2~3%8D}venaY<9rCLjwj5X#2`R15M0nSlRn&I9)Lr1)JDod5o^=hj@J^nWs$vum5M9jA=!+f6k4vz0~xJvH;6J'
    '87>^-KhQHa6zw?4&jNyAs|BqCrvIHGqM${N>=fsMroow%Tjj+qTw;?hEIedfduE&b<};--NBWBYLYQ-HmJQa?l-G39mS?Z2n'
    '@*SBCe-4rf?Ey~Vh3h@`f`VumJ2TXEUe^DRH(RgBS7kME<bhAVouu=9<$U}wX$HX_HZeBKQBg=?U9zH`|IhOOEx;_&<x`m`w'
    ')%}FjZ`KII-BGn<^g^{_4t_F3U`_q9iYlB0yHq7_2;;BAv!N<F}=CACWj<Yx1rmRQTA#j++ABcoC)7^M<Kd>4FzEN4mulQ&8'
    'R{TF4P_*!@&3yZ+TC+F<Eq_PnQS<k99?N%bDvSMCqO9E_qGjLs4t#626MMLA`8O`k>Qy7h9nmRpbkFlt_e{4o&rja)_zE+r?'
    ')ht3c$xRgY=g+VxygwDaoh(mc+b||jZ&IgX||YL=~W`Zg|ld*GnMmzZ>7eSJ6;6lD`8|rLQk@#Yw0~gLigiMjA?G`V;+p4(1'
    '>oXzcm~Djud+t;#E73Z8{Sxs;e4u>S2j-^xOk8(Gh<$Ao%#iEvYT?(D(CzXO{;fnHiCd><K>>Mn$0yN__(iQ!f~2q32t&;Cm'
    'G`xM54gd&yKF|IrOy5HYlDZDmkA`R#WEg$J!m;7xZ%rP=gd28VZx{!$w~_b!-exQtT)R`-+z4qB90PUFoB9tV*&RL)xt`~QI'
    'G_4<Z<V=nY&d8ZahM?~Y++OQS>>dZ5W?EehB>+7n;xrRI3?A^?0yORUV32MI^($Kzq7B{yx;^N*#gS`yi##UGg&$9|voFz4J'
    'QA@lEGw@r8<R7OVCtn}PM@qV(dd{74N^N7<qbc@ZxU*KqS!nOnTG(sAG6sf61-{}BuN)-qImmX*m$>@jQmF4;lt(#}Ef>uB+'
    'mytUQ3jVHj*9FbPzSa63$e&!8p+hd=no1+5ut-Y-xmYZSt(;|$v>JB!WeLma$^BOLH^8B;0sg*UFs44d|tEdZ_g5v$qbG}1<'
    'v#p4?aUZRrMlA4d-1!ZVAp8l)p!NkdAm^>H+tPYaR^(zm&+V`-6d5u_^QGH3&Uk&cpC`JY4GeGu&Bb{hV)GEsVDJlr0AT!fd'
    '<Cx!#6H-h93A6!@Z<7*Y5^+Law=JitY;qP~|2v1X2yv)EMBE9_sL4*n4l0)0djh714;hTiNelJJ<Tgy)#Cn-O>mA5!5*&BDt'
    'V!4`(M;h_P17Yy}AD)R7HZs#bR&=#1t#a%|zLA~CfFz5_=|A>hmR+k9RfU%`)=vUaHyJa^p8w8yXg2C^7w<p59*Me{gg(-XN'
    'wRQZH(u>8mGYs`&0*Qy$BfZoU6+BYhmc`MLUgY_y2k9m&u<OG5aoFP}_5PsOvlCy7e&#E!hy&ABd1N-I_h#orurMrz?}|OqX'
    'N~4H+eE={AnYTW>+480$-Ou~|Hd0{r0asrn=iOn>RETf9qJtvYgH`Svd~JsUh%C3$_6g@dj1d+6HC_K_ZgU<yk)q=zv47`W4'
    'w8Y&&>iy^P1SWg_rHg6vZRoI`SO_?jiB4NYMnjXxvQHsCQu7vzNYQp^JJ*yi%t15NbW%!C-+PzIAx3)oYliX?8Rs0kQnxad;'
    '*54?O(jZF|kavhlWul$*__r;8z;F|E2i5qlTj@Wn+V_H;m~+r8sb@1XFD6tozj$EnvZ)yaXX)a<P9SX0@{)3p#Osm-+plZ=q'
    'qqr@cZQC#LbAZd-|xx*^<%!&4YN|J!Ri*E!%)z9U^#d-6!6UjVF=^^zFOIVsC1yXNde!7igutum$YXMLXg1}#;WpClOOP{+W'
    'v03YdH$rhyaV5?CsEuM?$6+2)uOR06M>Gqh9#+rr$2IPkn}6LgJ#yxsN~Q{0n}n7;sHNNHh&Yed^qIoD4O%O+_Pk1jWiq9{H'
    'x!4xHzaXEje6$mCYgD6?sQopKFCK$o}CMfzyH0!x*invAo|!-5MS5>Z;~Q6YR+fYf_oaq_Mr4}WHs&y(`E0^KyG0GGLfgu*x'
    '?N|Zd=aLG+xMSiheB-<I3;~X*>14ww8bM80^i<s5ft>^>X}WcfHKpECPB*hX+L|yM%eYo@gXkeN|^~jD(gfoHq$_Wtdp@wvN'
    'qLRWU2Lue=h&y~v+8#A@x%x?5>;zR_l+UT`#7C_T)2UvmceNLw^|#gcBzdlOPeeiVIX=#4kBh`kFJE*kRz73ytvX%RKNzn2*'
    'PDdk>YGD;U*QX_-lYDL=Z-GO&vxn~NCB`#rjZ3iTl%4jJyXU`)ODM07&aX<B%0(#W7U<od5wEQ2?(y^yO=M`HSN@DM#*$I!?'
    '$MEF0o9Sc<@m}w#CiUboV7@(a8vc-!ijA;=yNm`OYre4bM`P}lqyT$SZnQ^)B^4z;RN7LH_!iP6)B~ST5<C<HH-SQ%YOR*{W'
    '{{4`<-B@=3t=YpG8gqcO0Sbj4_iK-M@P(U<V)|CRgZfA2&BBycS)nzh_jR1XU598{QTAd7*y%_aa)2W^XNI{wm_Wy3{-!!!K'
    '$FMhUU3#>$6gBhM<SW1Wmo$Y4Z7%DC%7>lX}^px0xAwZWs2zJ=sISrJxSfQwjAAUQl{{4=nu`EKL*!z1g|h$SU8QE#n#?sVB'
    '*l;r-g7JC8{>A={YP>fKJ0@8rIbje4e&5%HsC)7QLB^^MAWU0BOdo*vpSO?XaN939k=ddePE%<nj5YskT1zzhKkEb7g&Wc}B'
    'mj@X-XZ{~(*2^IuG>@_{`N^&7+!(3lW?|$06p<W4%3=j2E_Avqi&XRaQy#r<$Alt!cJ++=X_4;v%w1<EOemZCMfMPVU)HlnV'
    'kDO&*pO%mhl@NPg#g=&fJ8(fQzvEs+J0lzQ=FQie><g*uE$VHitbGR7Xa)5M3c#a)E9t@EK`p7LY)2aHvlk%Xz<e3%%Wn}>3'
    '0+;0>q?#CssGLz>OhoszH?_(*>Osf-iw;p%hb&<*73=6dZ6`E{Uy=Ez)f1>I0_sbmW#Q<s7L*S%p`-@3-*r97h={m)nHPJ%8'
    'kvvk|yS8z-r2`8{0u_rKg@V@}e`p%|5wezHY*ihkC(E9TxK}>!^d`)-FoUaJ`HIdr)_V&(o>qH9Ix2SFFY9IWP~M%^>xHpp*'
    '+pXl4+{R@BqYNKZX%<#NBjOj7Tn@)oYjCa&q>##l?)9bB3ndYIqZ)=@CaGA7jXVh`mUzqp3pQiHyIc9ITw&91NB7cS^45%=N'
    'fh$cQsS={qd4yi|3I_?E;<5IiP3x5QsFX8qxGEuL^_cyXhK7LP4<}o^-VO-Db;6~K-d<(ehYZ)Qu0L*V4>nNb!!I)6b#h#_+'
    'IN^Hk*~vkyo3b2xMeGO>;qo_%RX92`Jv}p14*A@q)V|#fqsS?;+y<2yDvO_AZtKD&Ry)yHRClI}Nrc37>OvN&SKISwq|m+}{'
    'H*kXPjv-XVwVD1&w2D<jHveyJFAtexn3_zxlq3*vzLI&Uxg!VX6hw~scBkXD;L}XB6iCXS2v=+!#oXJr=<azYAZALa{P1)AB'
    '?=1$$X$T)FY1j2c@g4D=RCjh3*f-d9rTGi9PAeG1T?QXkk|j^{jik%7weM+_M}i^ZgSOX9>7W>hZ7Cndz6Tn6~~Tr0A~3oX<'
    '0srpj>}(O=-+F%@@wB|G(io!Jx%e(#6X-h39vmAVY<5d<9uJYW8R$MWiGq4|S%Qdwm?LkhP8R-`@h2&pGFatA%FpRy;$m)XE'
    'RBF-=9=Dtu_O!gcp@}?oCUUFiFKQKK*3;uQehq+TWH0C0?=i9@z-zjN3BVnAcodJAw9wV`jJD+e?=wgkiM^-J=`C=IaA1!bz'
    '&D+vQF7C<Mh8t=0XdJ1BCA^;QPbu85{5CHnyVm36WaTlB&bT5k5K}Y6k}TEP&JFC`CQ{G#*2_md3w$a69wObQF3c;}^e)a{K'
    '<r(p$LtD~La%7ShnEJr9V@zt11u5L!><!|G?vsWCweTGYioI1Zv>b(^-^Sj++!4!pq>^-qD!)U;BgME2UI#6vvThF_~!H?JX'
    'TYg+ZyS%+vnrvjxC*+(8ss{<OJ-^*Tdj88hV!CBgG$}O8(}ND>}ZLK@IgrgS}FFwlmW)%oBQVYKnI_@`H~wASYEiOaOh3#++'
    'KdJ1a|b19o}L$*9|{W<J5!O4H6wI2v>TBH1+_=3n4+F0KB_JN$QxgWd-ptgKc8-6XQGH&KbgUTvvYi_Hx-lY~4U{s4S4_RrE'
    '(!@J-V#jJ@sXSg`}>mR;(8vF#V>b$bcJz{Na1aeu=(F}1SGMC(=`4ikUagj%bu?N#5t5yeNHI8}9tCjJBW`_~fBV$_Es|xi-'
    'Z`}etjF(c!)D%wiVY35Xno$}PKm+92S$q4!!XAyN$XV~5w!BB|Sr~CoBSPyre{dF2;%l{3rdZ0QUbPo-2@a>k3OrZoRVV$C!'
    'tIbo;LuP{7xn1qjawpn7%3Q-nD*l2@vI<|m9cU;M(6l55<G#Ma(E@Ml#AUEuKavzPBv^Oncah9L2b$uIv(m`k6qw5Y-96Sc('
    'Y93g>OPuvy7*TJd9N)?$(z0M>&+2`J^fCA+3ni8(-=T#PK&i=0f>Jwz3IGW?s?}(=!d(7Z$PdV0YVM)^94sH6NQ3Cva6RMka'
    '5kSuJ30rtGtem;BXw%?RK$TAQC6r-;LLtEo%up{?kAf{WBe*&FBI2zn2YYEI^<BadSb{$aYCus~53_u#M@`oo9NM<cWzJv7w'
    'IM?FRyF%#Bwo=NGRHTBXj`3@!3L%o+?g1#$UxA0Hi0qyX3qkO}Rdn1F3sI!yi<sL~d_GV|1dc@u1ZCIu&F|&4F>b3pf6eQ7r'
    'l&arJn}6dXzitM}?nOt~iD%H8y&$Lu@8CXwZw*kdn$V-GD<7nbl~rMfx7jV{4`f4(v(JlKX(9{M8_V5{QUjJY=wRR;sic;u6'
    'SAZ)9VIOD4keq`MZMX;2#KxmW@GDfv!3$ZtmhJB+8noG6$(6rMGCTZY!AYB3Nr9Lm^9dzLhLb^K)!%eCzEI}a8XPo&+{3*i*'
    'L;1Ye>B}yboLmnGsYHdP)6SNi(C{bv#mFl$ey<w1DMW=hu{8w>4T%)AX``bQy=4t<;wcqGqT|+C$6K%7~$!r<F<?8Isgl_XK'
    'XrS!Jh_;i0ANE9xIrrYyo_G>AQ#bYnxkdp$WnkID1IBx*hZxeGwJc|_p6c*gY|e-nRTo@3CP?y_oTx2ce~0?70Equ?|#D|j+'
    'BSiW-v9}M=fkgkK>3}UEPXvHtuyR=`%Pj)(^OX)e(v$>b8A7P!q<>X`V2^x{NgK(zB`&RdYhD+Ny8cbAMnDlx?n%`tJ(B(}K'
    'd#w~RJCk7c$0peXYCNIhE{b)u3y3?5dc5{$y~JyJo(%UwC80;t2t6d8A9=P#%BID>!hV|}L#ZR@yDOyYkb0(@Q7HDvpnTgtd'
    '-DSdYN-bGRH=sx6^%w#=sDy=Y|dg`a87<Y0|f%s1g#9&lUd_x2M3~P5Vw6<DGInIl~XT}v&I(oTJ1E++2ka=GoVjUZypDeFQ'
    'V+b@H>}!BFU9g??M#^^-^ZHa^!i~m%F_YR*ZJu5W?7@!##E&u^(WEhlYB^>}?E)duY5|xkqQFc)avdA=J|mVmui(GiC#yn3o'
    'Chlv;ypO3YGlfsOec?f9ddgnqDzYqu>bH<b5pT*S?<w9@_C(8);#T90yv0cdT&RxQ8}p82SU`p<n}{-TrNR&rt`WgBDJccxn'
    'ozD|yD76QXCf#q9pf*03qW#Y}@UQq2FQu|tvp<W@_OE7FMO74*vt-LFQdTyiF5_>S)GRH+EJ|H?IPV0mOH$(_`@}!ZMGHmQc'
    'Zg1Fg%u(|zEt*yr0rS{AU$=$cEIP2@vx|Je_ToH$25+68w;%W&LU7)O9;tbDt46(O?j@Rg1M^Txc9{1ebb?2QMP#gYUqgz$3'
    'iNTulX`%)(U{Y->6hw4JxFpJ4FNj{E17kN|K_ONw58$NPe}!vmCMrhYjN8f6Jl^r&*e12<}YSkMynw7$m(j^d6n+wojYpWlg'
    'w3ujAPL~519Y!IIeoulo%8dj|9V_T|x!-LZ!XKYLxcIm3pf4e%h&58?7gj+}Vh`kii>i-dR6uD@}eVqa|C^4R3D<$tX{B(;7'
    '}?WFA;cRS<gVhxD+Sp@co@JPTg=hNcJhJY-0;KXVuVxnKaA$DPiRb^anowjuXIP&_!Q#PG`brCu?`Jz9X;D~Nhw_W}PS4es*'
    'c|Kl}mnMg^5U%W_V15z(IiGnwR+Elu?mcF4u=QGK?YFbOB9n!N0^%Suu;hyanx*0qLWTm#YaXj_p(H#}N2J?G|60<34wBD$j'
    '9)<YnP1mEYHy7w}gdXG7K7U!y{;kZhsM|n-dhJ$hRgW{V&0;3^;CPxUlu}y|Tmbv!YP#u>^g_?ZUgwT7_X0od9b#@WNowmhg'
    '1s*CS;>XQqNc7lhS+m%0#&}7A<|o1)D_h|ss4lNA9W6YI9J!^qGnG-SuY^<f@MAHgE<Rn)IrH+v!yhwOj1idMhK~&WoY8W-W'
    '_%B`TqE{6FzrK<JDtU>K#<XSM*#{uc$lYbY`j+8E&It^)mQOG7?YrOW`h@^={7W@?7NcTU2o2A!I+l#G9?YN8Ie53iepqs$O'
    'Mpp^?nc6LL=(dz(J&xqP!8_ocR4sV7EPMlbfxH}wE}6V=CFQQZuQtecH+9|#e%9Y?A#$b4eYYJ*tRi@P4Ka3`0fO>irF9wQI'
    '*xZ1mu342amuVc+Jvn1warrrV1txbkIu156Q{8q}O-Ye>6qcLvDFnQ9B_Y<%<7ctqF@=k8*UPfi5UbdQ^yPvUnCk6K0e-FES'
    'XSX@10zI=)@8GB+&^!0kD++r$Te+oCPd(y1;+w6c(PPdz2Wau@X-so3qq0(ut>%H=s(L#kNIi>|_9LuQ6!pZ7v_rFpJGR&(Z'
    '2G)XFS$TRTM*8Dk9Pb=GQHHRs??*opqDDY^;3@u>^YC9XvR#`<0sOHxfWCv>=oh1qY-<xr(ST~g7<?R;g@7F%DnHLx2{)Jsh'
    '6*)momQ<Q^x`9bu5=&6?|r)o+#>>YeAL4o@F#&RkNwOQ?D7f;h!M&#J!EUbCKx^dlfx}mJ@oA;AW?uUCDz1X4*~eWMrhCDC!'
    'Y&EvRbkT&i(Y8Rbc=+=D}CFTecqjLHUE&8Zh_qC(nA=W}DImug<`0vpFphSY$d8`q2N`npR_7gu@1<0wl}4@?V;gZ$WH58U;'
    'p;k+Y>>1iPGtVkYmsWtTy%mmavQJkeby_g1iWDGkQQU?O4)4|f9oP3)cdekl*u+E*7k)C>3)H^z?2J;N{w9hQVMjGeX6pKES'
    'HubVErpJ+bZG0Cvju!7<7nR>O)v3oW)E;^?H}pX4bwhGa)aej>n*kuAM^u-4383jf_f84agT?KmzyIA(uZn#Ql7Ab`&RJ);r'
    'Lr`+eK`;_<3~M6Ybi@^6Up-1W(y8sw3R*g)VmoM#<P=Qi@i?RXu!E);Yz+uv4`t;32b(|of4=A{wzlahI$pXVbSM2Ff~0bw^'
    'W{bITX`lM?JNBKhnJnjyNConz3cQ3$=&d3P0+&`r(Hkragcg+tBdbhqNSLr^C4I0!iKT)w7Xis5gGtQ*7G4EQzTxqh3=@HA@'
    'p*fjBSrViBs?!>#5~ApR!>=ppf}h!uXzE2~jnRLhc)y$<!BzM!^yD9s@64E4r0ax^r^jGCk9jEs6SW0&E!RSr@}J?JfA=dNr'
    'd>}ROh4}hCqRTt5qsJHx~FIFONd~>B1bxJ6KdR`By%{zvACUi(WsyLnZ^2=$(Uj3-ogrgWug(R27T;6aFPbTTc#2gn)lWA3%'
    'hwf4<9|l6++*oz*xU&_t>lvGpujkxC&rq+vjf;LycQ=D5ISx$AsW&rL)Z+#O&4@d!)DCF#He*catx>*Y-<1UHRhfC%$yoj{6'
    'f(89;{D5{D@udPGU~DX&@<GlZ7Ms!g$xh+;8jLnOcag189DV{9w+L7I>V}5OL_o<wp%=!&7_%Rq4pFcV{B>f0;?|bcqijSNi'
    '4@h4?a$%tmmN~3C$!M>YYc+0j%v(*7sb|fUk_-e*3lHyO2@Tn;IkPwW(dOlh`4vEMwRo1^)6am7+u3%w9!z(40=js*HMJsL='
    '$cdHJC<d-05TY~z{9aL+0A?5+iIZiV;xBftLk+ix!l#oo&qs5e(H>cLF0)20ZmW+d<3dOwP)oiU5q&#3CWiZh=4;fD%hZ<!_'
    'BQCpUqu2|FqlX#fRvl4v`V$V>o-dzhP#}(9@c=79R@Z?2tEsgZlo2nc2K&g3}vn`o>eDd<H^-*fsX$<u)(ker5`GXZX^@3t='
    'HR-&D++a^oPh7^}X303L$2KcXy~CrUufP7f(Dk)*Nj=X^NGR|5sK*2H+!uPrSEi=VAN6p3%r}za<sNCP@9(C-M^@^+m>Bg=#'
    ';Tlp9|oaD+`$v+;L5Ue@YteW*Rz;W@g6P`&x+!fInE*VdcOPLgbBIlrCyFam!S2)6a;K$yfih#LjD8kyBRg39^aV_907N+=T'
    'C53&D`r9iPVczi!XAOakcDZL{V=!f_jn1Bc;Zo*1(>pl&5a2G79P)eC>-vLp@D8uOA$rr5t;G-=i;n&9j%rxSIu=nW5oIU;4'
    '?FdQneI*9G!e*FAtR>rG&q2QA)M&Dd6MzQ(vs#d|0JIy&rG`1(+ZddoKTVva|y$OiVr1t8MZfVvW>cldQ6jtuoQ87GIn4X~x'
    'rD`38XP|3NpDLM6~$Ax+vRlz*A$y^r#oLphz=K^sd7&Et5B=tszJ==0XiF(VcG%mY!N_#S|_zre4SS_e`@O3B-4fV8iZ;5P2'
    'hYboVdIuXEGik^5YC}CP--xtP+iJV{s{aNzjgyVaf638v%1L)JejV|_Zx!mTSm_CgHy@3-oq^n|ht~UA5(kEQqusO((~@MM-'
    'c(AdR~zcJsckIfF-UGYVy;D^%()`vo_dNKS=dt;TzT>92%)Fa%~-X^c;X$YmZRGg9lg*ih<Zmd>Kz&CRqP}hn}I|vY0Ew|%r'
    'c$Qe4r-ObE!r=Zv~sZb`ryA6!uyycZ#bpxH5ty*W;a>IJvUC%G7N5Ry7N{(y90L*JX*l^Vh>2=qupOa1XudnaDj)-qV;$T+f'
    'K#WUB}DJViK$J7;b~f{At8nDZI5RalCvGOkxP_Q<Md8gE%ny%l#pnMN(4sU^6zq28gKdPjzOqjwIK?A=Ckk4^&?lN|^W)_3b'
    'cJ&%&(4eXW+I%sOQTXE+z3QTd8&fos}+lx}OTVHi<H8#OrasJv84VPET!(JiOJCalHYeT(irMO@tIxU<;fqUWUm1sADshJdK'
    'GipJ-pe%zfu6G%Y#NOSEtn8(kUAd5B3HL>*%nJ;q#7Mp6Rdwj`iM`D+q~3v{UbXre(2f+Y@%$p1e?<cnU>wRU?kU(W*OGcbG'
    'L~Y>IDkDnLC(9Lp?>rG*HV&PLM0aQE0I+_dtk*fTvower@qwt+EB0Rr_lTtf`U8pOvPaoH#k%r`RYKuW@xsKTG?%zTK5MN4r'
    'usR*qE4SX{Df^te=s>WU7qXo|JjA9CtOC-6j|HY)qDeJwv_oT-l47V40bENncc+dU(_<s-eTcN3W@%*?jXWO@7O@m0~$VZX}'
    '<^WU6rN5gIvdw<3k!s)yNZCG*W7Lp?)1-NP#p^}d(R6ZP8BUd3W;B|ts-m?L7&moF>2Oht>mbapER=eRU(!gzT#T+>^naVDa'
    'pZRDD6#`zvzN#(L9Qrci!H|fYw)u|Vghl+7!|KST5;A^*SZAiSp^l(ok%<2A_LSiqq$<&L{-MqEA=djV|sHaT5l^SQbW^yH^'
    'c<c34-?0ShMO%xCA(g<S%2ZMlx8l@`JLbcsUf>=0hc<CVjX+xKA84V@C5`wUTxm8M5_@S4MGJIbQ91Oz3=!oRuX-oEq%LkD)'
    'H{$<@6b?BF5O^_R<WQ**`VL+7n|Wmwq>WpzAaL3N(elBhSWn1I2EP&s!hH4;#)gZ)N_mpaA~&{{CGav*Gy{Pf)kj^q;hH-<-'
    '%%v2@AB+0-f)#m9A6?dSz~;eQh?<BFc1xs{ASX1MVbCXtC#GqKkSnFHfU+C{S-&%qDX;QJ~%wyfPJOEn02r#k=5<aQ`+qn-{'
    'zwX@RdDC-vl0#i0~;o>T;TEH(6&13xQPs|3A*sCQ77)Efutfpk-#p5IHfNU0ZDrUSNd)&b&hKVwSdwtze<=Z(m9D^0ytYTX='
    '~NDd#)#ToAy2^qzv(5bZa?(x6A(A~Jj)=dPnmSK)%MV`8@tOWjERZ`s2pjVXV%3(?71LHtFm^x;?#PheTr27dm3mG8lW?pu*'
    '9v}`C-_(@QcvF$PX_}}v*J!-@>Z^^pS*_G-r~YeYP09IO$=_r8u0yD>H=pI_oKCezCm~1_^;SNFTexx+xcVVUtroj=cOQ`Cx'
    'OH?Dg@d!-eDlqq-z%Vh;XB<u=v9Pyarc5|tos;3@=c?#o0{h7Ez)iVwO?`6L*iMX<Ito{z4TH~YBkW(qr-!Ry)5-xtx4`AxT'
    '#XE)SywZyv&6iytpEo7eKuamhJxw>1VyPybOOKgnAm>$%VZVp;w%P{9!53`}?3c>LKy07-;2Q5AJol>JAcIGKjDHF<Ras=xF'
    'MpuA36b1EDvA%5R!e51!6o(Ql?O>dn6Di#cu7OE2~01}o~e$rCYD3T&liI|`{2dnoi!g!0kjRsMAO!&PoB08dwi)?39#R`{q'
    'gz8POyUY*1bo}8qr)LSkSdIeq!IyfrfY({a^>wV*kzCQiPAw~zDk>gnE6+V+3%;2J0vAnlC1AK#??aa(H)c<CXbND#C!XGNA'
    't~d8;AR3yemqF^usRx~0q6($oR4oWH9);BCz=9br{1q`2bszA9Xh=PH209OMXHjnjA6(`s?+5(NA0YMM&ojvs>w4uvuh7eoH'
    'usJWi~BW-qF(=-Kn(OAbtIO2<VSwuni>6)p%;z4k?m&8z8Z=-J=Dt}^&-slV2lMO_!K@}?Daao*vonf_l3@G1_Qk|$((Cw%a'
    ')i!z^&NS`v6(DBK9)iLH-!rx<Ij~M!k}uSM(L|1BgO@fr6;l`z929O;aj1Tl(%j$Cw1VU;YtjGE*_?y()=W9n{Mr_2Mq#DlF'
    'b6<exsVH=nt#q03aB2))Lsx9qArDfKw`R(J-y439Ai*|9^t_{o*Bp;t8Z3Xg)Q_l+caT3w=eid#kK<)WS}$<0f>hKza*E!3l'
    'Wsi)$n7ca!<{6&Zhd8wzXwl~SR)?<^aE11QuxLVKinoYeAS5~p3%iRZ{)<-8PRij?%&@<FaYGi25aXslOrnr@aUJmL_L&Y-e'
    'IG>k#ufD2Z><Q|%N%_=MaXg&Q(ag|_JzyT69-ynM$hy@PDBr<L%aE_Gz(dg5#mA9y_#i$2#Xa2PfR|RGe$AM|a!2{l(@njDL'
    '(FIo5AlUiSNE_s)cfX}Ld2f$Xf5lDb=r!hw<J6DruZK(bZH|e_2%T%YviY1GaFW7F5o6nPmx7pNh1&SG&``+)Vmp;!{4!&aA'
    'C-$eCTPW-l6c5I{F%3ItY*O)rER}IrRow?LdimP14Ee^-Hl<k=3rT5j(@w?e(U-8SNCa6@qUicdF5to14>{;6mi5UMt%V71~'
    'm!UZA}Z*S`(-axacT=tu40evlV?z`Yee?p7ER*VMar>P@|`j}8tFv4?@w6MYQ+6rPB_hC~8Zka`0-^}Z><`dtD&7)kDr26{7'
    '`R@0ECPN}Lp-`1{ULr;C>Jvh!W)5ttq97Vm^{L~`_Q;!CgHhxo`Dd9P8Ug~L-dzq*g#GYqAV|itjQD@eN)I7trj6=EBJHpZA'
    '16%wZeGPLg_N#TJUQfFPau|Ai-xde>iWyn?4daFTJYXd+sHZx;0x2z#QV&%lUf!5?MBj8HYo7aRVbsf5g^MZd`9C9E)9^izq'
    'S(fut1+MRr=G@f<!sag>`CmZka&Tyd(y3ahI?dF51t)hqRU@8Jg_p{1HBW=g;4LCBB&=jcj1R#PY6Ac{uU(l;;3h7G^8GS5K'
    'K)cWx8-!&9lleHRCN?62=csIN9>lOh)Wgj(RbLJzvg@mZbjKm=`H(4V2{m_t%HLjMNKS5YSajYr~61HK!hAumCu_u6OwLp_o'
    '$^z_Yd9(fOpFB)_G;O5tG8bB$HVp!DfvOYRAF5qO@I>Ebm>n|f2z5q|0L8K>>?-mGIJFgKoB&qqDl($dw<gFS8Y%BrrQ0S|)'
    'UmpqfQymaVkrXE)AxU@s!A^DEJ=Jh<Adid%&rJiK5%-+xVN52nl%8)G%JSGEVMBgq>0iGnC4Vq@o+AhdE8aLlB>V*x_cb#oC'
    '8jUJ+Gcpp1wbZD`C1GpCEr}N+q}~dP`<m!>Ed-MKcQahA_ci<<6WznZBM<f9?MLUNo6+-mwMY_N)^}te6;`2SqGAz4y=gJ0!'
    'Y%e@Xwuvl-{IvF4;-Urrc;Q$;wD$JQ7>*@&pQi4+OK7wj?o4^O-XK+(Uq{&vxx_1Z#$cJHa9z69(QU^J!IM;K7$?H!=s}E`;'
    'o(=zgv&O!-wZ%as}<)ndi3`%5dHMmQ7SOVyGubhuw^61s^P=Bb4@LLFwV=Od<AW<<y%S74>4Io{w=X`>L<bBv;e8vV?jo%UP'
    'rzVcpK=oe@XpsMtN(TJC1_<kagYo&4#AtdEI1gB(h6o!@$|meiYO)|Cyl1Bh56#L`}4#+&VCPjO!v5%uDvo{xG~&tt@5PZRb'
    'e?Ti(g;1nvAdLtM~Hq^_N;zskX5B^b@rJ}g&W0lUa0rhNN1jL>z_4>53)T2``C5Sy`??1#Iz|P`mijMBAeyNv(dT~<EtL$hy'
    'vs<%f>=o0*g&Sz`hts4|Zv-_wL%m#LuP?3Lalbsz#3doruF`p_2k+?513fB`k?K-!I{M)4G)u1=XByM#2U+H{n-5r1%I)-at'
    '+7%MU03XXOqTsJM-{;r1l)>P&yAbaqlS7l^IYjGRrPu-ajXj2*5gW$MC7+smU>7%=+DkX%qXY7vpY5IPWP#AYcz^-6@|05Ox'
    't3H1v#PZXj`KtK?Rar=BM5=jc@IO_kjGXx)KSlp`L1vD}&x3nO6fD@%*ED6_$E9whUjs43;eL-mSmNH$!uoxlE;4Qk&BZJ?~'
    '{ml2Yq66R^h%dCc=}qZfOTN7=+AIiw~j+Zp!V$EeosYGi-QP_NPs@_jAP!;Dw@u$$jjS?XCAUtrGy=?71zvM0Ef+RKK$*@o7'
    '$8Orx?CExz-*OJs8CGA!^uhHVMC!O27`u=<GL%esDrn>{a%o27sqQ5j~$55}z*MfS3gqq$U2d-GZ7E;eE3rIk$&5$gsAKn^a'
    'nyEd9dwR}Hx>!oB#8^^}+ibU6Sx*U-I;>2u{;!CuMCG5(NoPG5z9a0TV*XAmfjvXLWbVm-jXW!3p8U4bQZFV&on{&739bY-`'
    'DW6ks<RNfuYjkYEK$gDo6++uqvKvE$t73c6VQ8K?e|By+(Yw#q%*g1)T=~8!%#295T33pKA!xxCQ>hSHF7%h?^{gx%%C01v>'
    'xG>i+bss4aqrf^gK(IYJ2qk6jINUdqML6c^7vj_Rm`Z>>29iyLFaL@AOA@_fZq|5PD!in*B~M4ERiAWv>F%qZ7Jw-0+d`iRx'
    'j`k$Ug36hE<uiW!Tc-gr{4ml=A54Sb&QgBof*7-qrt?o`$^*GZSB8$4&lCux$`*}0f^R<dpOP%k}_NP4kXg@5FL%cv{$vYJ{'
    'U0;Pq$m8b>Ws#Nw2^?ccEPwBxt&<p;C2Q^A@trjdeD5HT?rs);`XM>X((2<?RQIx<q%3O?-R3mnHrSWPy>Sd_9v1T2`Ua)~{'
    'NxlEYHttmjlJ>_p&LK-@S5~E;3QPy6p<dOf*OxVGWe<Kc$lksUn<w`Nv^LF*DLcC*mT6udv4_fWrUCqdX*?j`oUQk`l54z*P'
    'lc$P#W&14Y7pNvJLkM{_7(n~)@yUKNWIy)xmi`}We{Sto?_20_v{Al|E8?&xuYy7>7*&{s?<cUv$-j3dJOd{MLo2+vkao(g}'
    '&!O`_VqW!#9KM^(@JqjDOSwdlu<<AH#ME%_CGriVKi}|7Jnk%?htjRC06tW$_|F5jclWEP-b|n-hxfRrjMB*2=DUa88wae6W'
    'P*ZR5ro?^U9<M}pL2DWSJ4TD7tim&u@q<H;SGn|k0*b@%SwoW3oFdVcD0aW@dgqV9v%qkKIV);1<5sfIzlnhmem@{Z5x36tf'
    'i8Jag?M&iN$<^X<})B?E>WwZPh)PMYOsQ$qdD|el>s5dLp;8&5DbFXlD2>-_iyziw#Jx1FQw8(x&vmz<3i#?~T_rIxo8d#x2'
    '*m3GfQe4^K3gf8T?2>%z8Av=U@_ZUYJ%2JQ5Z43h2~SY*;6KEpeg4v5l4+S)saZpVO?$R)MPDNy^!R6-1|0{q5>T@RUPDk%?'
    '4ix_65kxxb6%d!2|>pd-kkVgp52Q761=E<bHuHtSjnaOws9*tyy7#J4^r=a_1_?ad*92ptBNGWl~B*_+jd|FE<3I^@A{%+sH'
    'aowK_SmxLGx%mc!`fJvmDf;(j^a4qyFtQbxlHP{yO0l0tyL+)DvUKT-OQe&EW$9>b+u}%;4{2Q%``;rrw+*`IM;V`lZmqsMl'
    'mwZDuG?&p+Yp%;<^oU3gGg(!ymnp*o%HxoPKaAi9Qn8mQOftqLTahkCt#xR2tx1|!+2CzX1&pq>Ri=MEa1$_+gnegVB`)#G^'
    'mZf*|XHz%mq0F?0ug49Dq!l2))m=?R#1G$K@5T79p=h9Qp>l3AYcBOjMQ*UOx_{}%!XIJtpNf#D-tHm5a+q@f!j-j3=>V4B6'
    '_^3A+z^@@51(Uq~B$=3;%v!{!^4&I4ALu!xV~lFany0x30e=D%gJlhT%3o>V?kzkpi?8C7xrVcn%O7sc!GruIfy~A$oOccUb'
    'aRbHdg@_~j}$|_7Ol3{i`h#1)qg_Nq1>|dcNOesND^EvZQHw&*fiA3OFb^cdH^|i!T!Ac0jHjL6qO!!>seOnNu^#5s7I&6Yi'
    'LB%EKCaLl|ptig7$c1eCL#<)&usavg(0Jw|%i9z8r#EX_5q22lcu#>U9nEN?6IrH)KNO_l7D@JsI?L`S)33uPW4oRFsVIz+R'
    'Nti<Ej{(*jS^c7^A%K_hv|w4M&?-My<%>>28n2fYaDRelxMwpy7Xg>;4idvn#Hp3)u#Yt^56KCu@i^#Ucm0QIa~maQbst!SW'
    'LM^3%2p<dCEcbr&W)~h`ASpGeXq>GVr)uEokkV*Okw+hyxA)~2esTU~eg|r@Z9jG|)R#uj!_cAn4uPdkCT|>R1p_ljDp2`mn'
    'v1*$s&&*_Wj91o?fW1a_sMl;Kt=^<ha4U#CFZIApS^j7K^+mLo{K_iivM{gg-o;(@9m*<)dYguN1)EDv6hOTJqZKaeu^Gn#v'
    '=FIhWzVIny*TRef#ukLlhg}oRZMdID{1eA<=%^5V=rics3YjOx14bHThrvqT|>Q5P_LiAmOtp#EWM>O?nyINq>sx~m8h50%F'
    'QD6Du}(n#9pwpCn@Rqs24tnyGji8#*BJB4Gl~g^=PG`Cy)du(iojMPt=P;6v-y_6x+jPHgVsJnb?z+^t{x=X+8gd@=DClMMJ'
    '$>Qcnl;WG&n(I}bR{Qj`{#g^Q_}>QOIpu9&o2uVsvC+3a1t%C5$2XZ-pi_C_S{WLR2nna66(mva7tkfZ5l93C8;W9s#ExIxL'
    'NSK(Pbq4b;`w8Bb<Q`Mv%WVvlBx$@33L$5j>1cG{uM9u8I_%+UB%B7wl;4%{t_m8|;$H|q0BaFktgY!u}EzpxSGb&uxv!Pe`'
    'H!5Opy5vb^MZMN+wpuN}36-y?2XA}*_1D|2rg9^<J^J1irNTIw1okuDbHrX$NzZ#1O^oGn?5)zoLoxZa-lm*-odT%`(A(SH+'
    'eh%7OX}(I{j8PNV;p+ZWt5^I$*t1lN?fi>+Mc2w63+_dQXlk(*=PkHeg8e1aKT+%no!bnE<`RnRXo7na>7q;aE{N-yvP){xQ'
    '(=fLxA3w5W9OvN9U1x13ikYMs+>=EJiu?cREw{Qd&mpQSZHt*L|V>37aEzBCve*-n$z1*mI0Ue|-`ADOT6l;s5Kz!k$#>(RE'
    'AIlAN~3@nWx25cLpwNBg^9ir71k)YCOaETdjEQ(WPjTtaqhMd=qJGf~ec^jfb6BE>jMYjgsiyzfQa)%V|1wIJ{k?ItkqrbRv'
    'Y0V(-a*4J;qJK@hvs_hPBN1ORT0`&y)_I7RP0rd{fAN2-VPv<31uJi`1s?eL7E-w`;-G3kx^}KzI=Ifzo)nIbZGn$OpBXE%Y'
    '>ieF`o|3j-zwu{?o00EJn0Svr-=rQt(E@VZLR>`wdHaC8FFmnawZdK*)B{_+ffhQ2sMo9Jp&%GpnPz3~j8vO?Hlw_ajMpX6t'
    'i0QvZy&>IUJ&NVbKh5ydp6V71^39hkAJ|tn|~H@V;%hB;WS!7YOh;_gS;oPbpxpvoMAZ_Aqq>IQr6LS2sUy1RlS8fQ}UWzJ*'
    'ejqdu<u@)N|Y>9X<4%K^6I<$<#xtVG4`MEOqy`9p>@(fVXu$k+a6P+0}A3BZ7JdhnU*#eHo6UBR<4(;FpBwfO>Xu&zI~HnhJ'
    '&i>ecB0ctJfALipb&o2v!&T(6baU(Y4>M&l>%-@J8IomcF=r*IaRI$XQK=sGg+hK0QV^IY=X6afUx+taYP*X`)M40#}c2gSU'
    '-T?zD{u!mVMaPGi`-r)#~edX=p3ck?+x+~j-+(Eh%-hS#;-eIcve&QS+#z1%Kn)GmOvDcDQuU+ZFo_{9Ua|zP-289%tt~*4#'
    'dDGH;qH`f(o<DAO^OyNHH*@FAKI(Da@mijgc)YO33w^u$w%j|w_dgF>Pl!En?#IbY2fcoF>eb^6ZlN=Q$htXxgu9wk%Av`XR'
    '!o8mQR%|o)yRIWcY;MB#bq+KL6)1yJfx$xmaZ=99mWIC7Z&N@L-wG>F*>nV9`$;l>+Bn6cDhUZsRWyUbj47w;ZSdaHtIk<JH'
    '?Hno_dN~{*DH@D!+*aZQRK}{K1)FiA`|{`saD1o-dKLWnY5Ws~GhTj`qJ)jy>Miuo@mC#9o=MqP@P;gtZb|Ixy7BmEi(_8rG'
    '@Fxyn+{t-{&Vdp$4pRL>F>r}eBw3^obz2Oiej<EXcO^TrJ|x<ylOGcI%8OqJ(uYM|bsw0#jxy@La%;W4_MjdHIA1xHRGWlh!'
    '2Fw~2rUb#7LM(Wvqq8g}Iz5xq+KSVw9he?-ufB3`uF)1!xgIND_-nbD>y>8ezsuOJ_)zNehHx>1EkGv}zLi*K!dU(+mqn96h'
    'MAYfhQLk6C<KG1*T|l~7Hj3$$bZ$}YBB)oorM%y30I5eE-dS<g-{$Z#@A|br{_)!Sjr`Q>L{pEex6KY8Z`s5-zwX@*e`M2cV'
    '!(eLn|dAb0KNtP-|@U7f1l0hF&S@NFHMH~<=&pJ%ez0K95)U1di|jjgS_B_j)v%LP(!`!--r#DdUUS3)FXj*M(%FLC~T(!mh'
    'o(YOa`gP)m}Ko1)T@XL+ZtdJ=j3|=%bI;lk(r_*%ga=Lc^hy>+;oG@gl6@cJYC(?Kr@x2k(t<>F^KYLoJ;<_WN{Ww4lG6kwW'
    'Z+wO`e#hp;<4{SM>w48hmaa5OyK{E4@TYX(<%HLniT3pH_bPp*ulj~kp^nG93!5AR7*Tq>9c5luZLo)z(ea6K}`?b;qHz%6('
    'Mp7RVBUxVjBK!75D%chgzZo1U#Yyt;4Ir;l{Hu-A`)JxUQ2sd>Ps!cryc_L1Md--aDy?^AO9$ZGF26~X=&eec=Zeh=&UQ<rJ'
    'R<)_;E9_mROh&z{d>hyQJ9D5HNxd5%`Qm1#i9Ji}b!~yy?O4>~>JKT#0oSpq=hJ#!Q3T|8<a)0Y=P&Qqdbz~jVWp|pAD(^Z5'
    '8&RQ<W)7BdSE(Wm}iN-2B|*vLfaYb{0Xii^{nj`%MaB5941MK`+m-Qk$96SkJJlO55*oFO!L|hkTn~6*CHnJZhjPq^(;+Xq0'
    'Eq7DET%!-MhBd<NewY_4qR(?EKW@Ahha!iPXb|j4$gZ_Ef1ChMq3$WucyF-@27OTkMtE#7%ko!Y%BzUyBxdts<z$o2=F^&nB'
    'T3NBMK>Z*S81jX96;_ejie;Q+3jdRIfk%G9CWbvgBJd=!eC(cO#~>cOHe=BXXjdL2Q%F6OE5vV?lL){AevYf(=KJk*9Ak?6v'
    'QB~tHDW;XC;$_c*8Qg1LEeix3jVK4vA22DS(XBrvqq_QLSNQonR?X1bD?XcI%Th&vh9wQVu22zfzK6sgMT}LQ?%~66#J^mP{'
    'o)Ce=XOZUZ;l9TRo0MZOw6NwTxYy++yN@JsBNBSiJzNav+jcw9@c?k)d*X|mh(maa)PpCR0-GIfW&p3jyTb={#Ex#4Ys0R1-'
    '{@ssmwE?Bd6XVECa7|TJCKMyP<sPIy-|z3hLf+cMn$RT6!u*Ifp%W#rK293WRn0Y!j&J_d=NlAU>9?BAU=lFLmkJg*IlXizH'
    'e?NihA$)+~mCpZUpt#Wz<_QZVxxnbGegZUN1NGMk4l<sn?TH@4I1sv6o?V#k6m|mAwY@PO?;zdalJ@E6Pkc{bleJ87@K%)SD'
    ';6#oQLP9<x(h=P`H>0uRG0;&s{J3P?Tii4~~lCb$vJjE_E27kf7<M!kca3GRr7S8`JCbl5l48@bqXOY&8vp1nvxy>`m&>@~f'
    'VTF+vehkAsoIpms4Jz^<5%0-@d#$+Ab_pw(YXI_|k?7G{`SXXIf#EQLcrS@?1Lr<f<e2UY%DJEBB)cY=fikpghtY?}T;Vz|r'
    'MXid|vqy^kx6o|vWx5OARC8BEZb_(z^#GyfT<VF(gw_+SUwl1eC-uIVABcdSpx%4VZ;rTSy)|hwV_i<YkJ66oje>eddGlM1V'
    '(;MO<ghgAWlwQ?8K@_kxQ2Rhi@BAgo)}&s?eN9iX7jbz3cLsoa*gr2o=rW*5s2<5LF$Re2!C(zMj_&Lr<d`b|277Tpq_ZAaD'
    'odLg4X|>f_gX7x(^hP>_%A>=%k*m;g!RalM~g?q)ffx@bo*aDQ=(jGg7Z-ni;jDp1>Y$y{0V`y`~rhuFPVpici283ZH|DgNM'
    'P4TD%3{&v}gUm+aTwQ{3$R_uqTpd4$TTcQw$#wG&)OZ*SgEFY84Y_R6E)z6i;$=+yNN^DJg)?Pq}0`{yypy#t-pi-2DC6t~B'
    '$hHQH38L1bums?fpL1~ZpuB7D+xCdVL*8!YF^Bgpnr?~I??WUX#Zq$TwO6vW&Jn8}P&@2F+bz<lBa$`@6&)(t5qksPM5$Zh!'
    '@F`NSFVAmtjO+orL~Ej-)?v@|GGZ3gDnh-cBy(-Cb~_qj%{aa_D`7tnRFTpqu760`+rZUBz4cC6wL5#~VmB=Jd`?qGyBfsaK'
    '~D0a)WbmTC4*0qdeRx?JR^IEE>WaQ2eE<UNNQq)$I_Ch*ADwewPKnU?bv;^R?vY8WS)9EqqrY2GU~l=J1TQ&xaLAHl6vX78K'
    's#icRY(`dqKJ9cON*?Aoh-O3O+9NL_C5-H=(hiM!jgMmo>%3EY(VJQ&s6$uWzK@=nH$v)Z<#O+2S${#99*`YBg=$#+4xa=Nu'
    '1e^Ox;6zGi=vkc~*arYrbbZAMvh1h%4~zw9vduDVmqgmF*3MCzrRTq&!t*YR!FdgUJY_jNj+QrtoQ9Cr`BM(s<H2ZsmQrJfD'
    'GlOqk(i>&HpPH{Qv2I=Qe=(#@!S&0-^k$Peh59g8FeDhYk2wS*qe4uR$ytWW?O(761e^K$SC<F1$ZF`Wpg{OvjFStGOF9a41'
    'J+ijuMP3Z`Zpf(@xry8Dlny;1_pD7e-r?{_GYyqJa9-Kp<rmZr_`$WqJW`Lxu?Fh(Vx(TiE-t4YOP}Hrli${ZdKS@uZSV>_='
    'Xol=2G0R+07d?mrm$9aa#w&Pys-t(nmo0|m+-xsuklY~rM39WH!Gm|sT_LH!VNMnntBl_?ntksZH9eRc6nE06Q1Hdv|T)IYu'
    '$v@Fuk(RYlC~%g~|Avky0&qcyjEg-pN63>J4I~Ud9xcQ_r$cNtNOnr597xYp`l*y|yjz+AWKET>T;2IN(}7>NUk?8W)2?A->'
    '*fy)JlZ7Yca?gSKC*K!VF>_^x_udhfk20)A&}e^jR4jZ{*vjETKXsd*I2y?y5`D9w(<Xv=Q?N#$MZR}l8{adXRu(xP1;!-W+'
    '0Ffa9b(Y*|w;^wBFk#D+$-s~$?p`P7_K%znS;dNW<@$PPbdTp_ghNyI@$7P{Sy{0Ak1nT$z%;*zbzOG?&?<#oeF)G4mIpA()'
    'L~=~Ms#i)oV>8MzZ_i6O#GZy3<#bDG2S+C-$JnHW@V!Al_4=_=4^rF=g+1o6%QO86eaC|;L%nvp-Q?5)-n9hv+DI;VIYd1Wd'
    '2L`Cys_<}9=-;$u-$r{(~v(CMP1x$t3ZN#)oIvL9EJ8$m|hQ2?|L-J)>A<5MzNc?9ki#4RB!%c-+TMTKrh;18HC>PBg|j<d`'
    'etl&%37q#lk~>TC9P3-(@K5^}N(G19;kul`BI%49H8{Ett_mmbI|=+Q!XW{uHSPPny<VZj--96W<-k*s|W%MnJasGtSI*Q%v'
    'abUPg<KKEFlcy(gRo$cx{8n~<5tt57ef_SWOhW)$1a=tA+XqakO_Tj!Hv4}{($Yd8hMC+AKA)O%#@X#nv~tT>FJp5*FdKQ_V'
    '5RM_)T&)DVFZ8hVSw#Frk2yX$tN(RB&&IF4!mdy9snj@Z37K^!Hsm!c>jo*IzRbm>iM!i4ZSXVonQMA((b}OKGH)81V?D<eq'
    'yF2#Fxr4}VhBdE@MZl9|l!r*cqe$xY;oSzIW=1^q&hk>vteDj;#VwqA7Sjm#HAeDb3Q4?v%%jF0x%&Ql-YF`N*rO7u7f(Hxd'
    '+Rr|-G$UOv9gQJ+Al{Qd!ec2gOHpP<-G%u`TjE;$i3r7p4W~ds5gL59mL*Xm_)twg}ngvOp2>Xf54^4v7nySpe2yj3NLpLUL'
    '50=5%)6)^N)`H_S*~l;`bl_n3{SBK8X1DD7=4*z}u|?^~9Rmf!nhPL67ITV*l(g{5Dy**z-}Zcfy(Z=w#3b{8<j3!?<C+tP^'
    '{F>KPLio!k>#nw_gN_3T`>%~vr3f5dk1-ee_o_L`+mnM~+KAI(S;g*z#W?(Obg1*rGsz8D5PaQYZ>l<~#eaDFR|V;g&3>h<i'
    '8=ATL2`Bs1)n(PhwS*%2z^R|Y1y62Q<8;!a8QqP&iW0J`{+qea(N2^mCSzANt7a{cYP_OU-<?hJ)7~a|*I=)z=dy&u+xH^_I'
    '?&RBVzxCv}sP+y6)a&(q$UGjNo&n8<3H@8=BKWZ1%T7I0*qhL8K+tG3iltt&IPkgma|Pm>zFgMvV{S8WajDFL;@Y+AYthV;Q'
    't!siL=bx4qxhp4mB?+wmZOKNV$Pe+e(S`Ex3+iSQm@y?E`~2TK7nE$a!&zz---7e4tgn%;5yVZvnx8wO+w@qTHyogEiJVQQ+'
    'm{~#wUz>7I?7d@ndfCd6<e|4@UH^UB4CyJ+u|Q5gu2$5!}<b8U1=m32vnVx71G3L+{bIzBu;exKIT=MC$c8@{S*Qq4!AO?o<'
    'tWw&3ffqaN%1!=$){VGr}%;;7eLT5J^sJ%aw7IH$)Kcu?+nrt^Y+%vCAx(P)|HV9#r(d;^h(?F*s!#LG87y2)R_|Kr1c3Kre'
    'L-K?J0`x2;f{3xx^JN`BhC!Vxd#6ZT<<KcIy<5U@YmbT;Ku!pI!SxTGGKdn5=8gm5&AZcl#T}*b1&}(x~Qn89bXxnR>+-_z$'
    'l~w`jffQWxfbXUSv~@nAck`oloKEKQZyjE~ag$Fg`>1!bd!Figmexb+{WG7^^Qk?2^CND-Ct>L@1NGD$Mg{eRzaE&S4f<wwr'
    'GRPWIZD_S-Ld3}LX;l$B(e4Yi}ws%`?ZQukBCu1*<^AUeAlkqH-pwic8gqF{|Kpv&p74Qx!^-C-tbYcTYQGQUp=Y!-S8wW^}'
    'dyaie7v)JpHaf?1}CLryc^3;0YHK8ao<uLhDVCEB~c8E-x*-WyRuBt69KK2JwO|G>J^wA!B+v!s-Zo<${qOunao5D%8WK#!V'
    'mf#4;L4yBi+r*^l4!QtxKr&5Tav>Uw*?q14nnkx@_OlbmFcdg|Eov~W%Pwh;NjJGl)~B=rD$OKsiY19j&u+=c9<BqKAU>}Po'
    'FlCLR2?~l%T$eUu_7AtvB#S2jn-g+}gy*uYE!QI7_^KAGiztmF_d&7*>gWqC5T?^OrF^Zd3ZqP!hhuA~#X&p}{Ug(8RV~}=4'
    'QarM8l|QBn&#5#h-`#{NA3VLe?ow}k-J;${H`o2tD_rVTEWzEyn%*fYsgr!I3{|mroGrnX?P>J-k<{ZEu1ReRl6zOcW3*VUh'
    'p~WyugQ;H2m<BQer;a{8(y_-H!DTG<Q7KE)E;0BUc=_aO?V1=Zyg_7=g;8*VB(D%E+oNXYBPAGd#ndn0D5PqLP;IxPH-U#OK'
    '^h*EWN&ToW<&0m@|(>_Hi#?z5+D3a;aGAS&8nFU|(xV>lB}4C`EQhe1x+rsj0WNo?{=)kG)Q}t9dPVzfu|Qo+G`|wQ-}U_b9'
    'QKk%M{;<$AE#F+7tM`m8w>q@F436%>HGOTfJnsQ1<aunv>mw&?7(bZ_IvHZy8Qz4i4xYq%J2p-i0Z>27Rj9%ZRkH^Ze~I_!O'
    '$nR;hV!g`jqu-E4TRo33H$5fDdrmR=g_v2+?)TPUp|EqZFxw-DrB1*q@aZ*oSL>yf^gRZ5e-c6syO1jnDZg=B0qOQBSi9+wz'
    'Up6$?`YP4V@KEnG&D362>R~g3Z)M<~S;`WhjX7(BSJvHdNC#8OCc!O|dio=pdI&x%<85neZA>UMGe${061RC9-^>uc@hPx(V'
    '`F3E)?fbems_`hcpDqH@#T%K?taGJ-fm^6=Mz&y)wQ(D)I-A+kZNZ`aNA3Zy`ddenXeZm^*Hs6)+?-=Q9kvYjJMq^hI$j?*b'
    'tA33@XFK-t}uKni*c|ajkd5+Dp3;+)n%RpM6pgpm+N(B5n!%;Y*suUPsT(GyT-#+&eC|oAC&JmrukmbDXlscgDlcjKc|T&z('
    'j9>Y2J;frY&hQ7;GfnhDKW%AD~05+h#E0PZOYy)~}`fuP<EzK#Y<80&mH!?T@s!><KzI?(gRZOub`kULkUxEG+F@&rrf$(4U'
    'T68mbF@H@-g+mIx<o|RkFfkx~V)x;eg^{~H@345)jX46x;i=`PhHsF*-C6?0Eu!r^oHv*T@T<XDpH~Dtj4Y8fZ*EQV3K_K-c'
    '(9<sVMqk{s@38HL)Ry7|%Og4U(r)vfWS-uWN<H`Mc3^fh>Q>lOqaI=}ODmVRf?Z(7H)mmStwm`iPU8}GO|7VR!*>tTr}b{~#'
    'asMOJi93lX~auC{bFzAV|!2=<JjE~Q%6zkon%XJwGFbwOFiK}V8mXX3VVvwd+V(%*lRBF8JM<*dNE%dP~)@K*H{Jo<Gt8}t='
    'vET=}&9HdS75_g|A=$;x=xq2dT$F$f<ZEUh0jX*xMCNf&D#6hN-xl_DF}+!_wZFE~)1=R}s`RVs9*|m!*~4=AV4g6?<*!8QB'
    'XsRDjfjHzM__;IQWzVL{?q;b&pMRTK(&>(G|{_~Z4DEb8HQ+DGWW@{xGPch%yhp0e2Mbd*P$oqM>uBk1Siyvpg>nS6F6du1='
    'RZ%dA~+*qk+QO}6II<+&@srOdu+8#)~xBS#=wOsoF61W-!zN1WRs8zyY&o1p<`;#xOONUkj^)@hW!33VOdWPF+pz0vIMMB<O'
    'cke_-Nj*iew+S<T%A&Ait>f;22^?IC+}$0;l%CYjSal=!Bp>v^fA4sBoVA}3KAz@VK(h?wjo2Gc>Mf+raa-bZFZyWd)a+>RR'
    'vOQKDPS*qS&w_v6YEoH5qsDF6o|FRt&E!pJrry3?53#r@rQtVp((y-srQ$^B-3mYiPue`^~ALve*Fk8v9rB$4fSGF)NwWkf;'
    '7;3bmGk3Wu;!vP;b1NxGAXj)>6s=79sTl)N7$-Cz7e%l+q16J+mjcY!d$iN54t`r=DaP#oo0)h2nZN_3WWL<lY9fIskgNAvQ'
    'h^QO_CBi>Ds0Y;1;9UKe-RHr01_F~i;6W6rlFNnypZx4-|@S6}UCPK|ftP;;ujpz-J=V@>Z7(vAzw)3eiz&5WMZSkIH;_RPp'
    '$t(v%LsJED|qtV2Dwh;AjIt4DF;aZ0NRxQ$Qa*}fT5piyu+agagR|NtS`4f`Z&;YdkNfOs=>UsQAfN?i{Nvj~AVB77D^%PRi'
    'L%mJ-ZPQKwdL75CK)H$A-QQ=PKd(CVka$*P?1<>1p3A*-mxhjq*#}l^>J1{7(VRV8);H7}Q|c|GYiL*rZjgGG4FTK?(oa1yN'
    'r7+-wH=+Dgr@|aP67lc@eTOE1b+aZOp;`=w<e?BnqAg&)!w>`I4}6z-HUbaw(iaKIH`wqz0D4Ho$8?bez&vf^<{BiNzv@>`o'
    'AR=3AX!{FZOaS-+q_1hwD9%@hJ7UN?z!F7hl%HDdj#R19K^8OsSW$kK0;$D}s7B!2-#0i|MBx6zoCparmL~L-9vMh70-+9!D'
    'vNdJx`1lc!hy^rvXCcm0~Rj<&&N-mPekd9Zgw6#8PIht%ubg@7cMSu1iJb=|w5+U|C|U0h|c7cg^Gqu$<Efym-fx<C9*ANA5'
    'lo{fyiW<~&TgFaqKFw`4c>ZRJzSc;?`G->%Qjkb2|P2#1WNnjlpd9J{-MBXG5B|feKX|nB<oO+&y#tkgdZEVCPtTy&;SltaM'
    '^xcYm*KX%7ny{eMvvP96K=5_%Zf*kgHanu=w|NKN3HloRNm60Y|M#qx;qHDFiap)UjFW<)cbvmwFS4u`v=9}*qh@ktT&b6)k'
    '879pq#3Tb&k-_|&)@Nx<Z=$F$3)YFV0S~1k3W!xdTVm({mGf+gJv!0wp+0}&oLOl_uWu<PoUo2O|H;H9?pNW4E0}k^KKWOq3'
    '*kTw}W(qr}$8U>g$pW)cZ;jyIRY7(bN-}Y*IQ4cXf}C6DIU>=eOY*<)Eq~M&(V^Y)m;N_1;oXaqY66jC%H|T&lmF0hj<<Apc'
    '-Q1DXL;bT}B{4^S=CvuBl)l2!lov4SKN-Ha|L94Iu*$(i`g!gwCfaJzR<^8x1I8P|jWK72Gz>2-tRWG`JKBS(%KTh@!VA2`N'
    '^vquTd+DGu_lW*gdUhe!hoZy<Hx95*~3(DBD%X-oJP(So=?uE~!ag7Hr<5T_$mR=Y><pUh>gs^1l{V9QZYZ1u1wZUY7yQKz5'
    'Sk8cnmAe2vk(&dtyBu?zdQkM+<aIxMwkgVean$Rukf2tg-dA7g5PPxI`!0@p$KuI9A01n=&wh>ykUxmjb6$~;tZ0yW!34J#{'
    '_8Zk?YL7<8G9|etQV;dTUGy|nMl3sa`AR+1E9L`m#lFc#9kK?SL#p?#Gg$){uY2BHglDz7tC&<@ToGTyeFsLe(D23@kBX}qT'
    'b2LKfgT@=);+0%SIH2SKJ3Jt@lXkFp9IuXE~X7Dob#~U5n?;U~k;1r&!v9n;Q%9AJMA(7fT}buF3bxxVp?vy}#VP3)aea87A'
    'qB4<GW%9nh|Wsci={T#$TSCF=Pb83eqQca=tt_vO_4D#InnSjXZMsZcxq*81Ngpc^~`>OFE_bDr55?xRpD{3t*3(DwA~H0ZY'
    'y&Tq-{XQr?>_S91<?X{M?pBHvITCFx?%`%`zL>EJg13^MJL$391;Wq|S?^bM)@8gd@-iYYt!ZydoZOT1YMS702E3lN&!5QUE'
    'er4mXcu5Q^$4u_|r5@eOFrS<)#pTR9O9l&G&<K(5_*<AsK6xa_hW`m^XT9cmW@|l>Dm%IEBOL=P!@*z>JP8@jZzt%pr_YVp8'
    '|xk}?@qL%QRl{jPafhLn)eE1ixu|sk*Q1|D;`Wsm|Tf42IX>K1B!brqI-eFvm&w?a@+S8MBVA+O{ml{W#a*sWjr~utfx%9J='
    'L|>(^F2qz{15bO1npD)H}g<JaG<XAoz~+Ll162_W3E?enNgb@%-t}&rE~k+)~em-XahGhfv=Y$Y#61>=q_fto1YTj6W6IX<{'
    'dBLRAVzQP1&Ri74yw?*Y02y%hP|KlVjLX)y3NWG|+5EcvI1y)GFE_4ZOV5;*vd1JncicaFPnj{$4{bjo-q-#QOE)Pq+}oc;w'
    'ORLi_d`0Tf|e@mYK{PWMxO^!SE)RRx5G?$`36;jWEUZKphsfU9pd{`Mfp?o6^US-ab8d0O(T5N(Fq4g}47S+<Y{c#{R<oytT'
    'sxGLv*|i#mir5QCy$SVZL|*EpKS1ln-th@<*uqnu>4J&_b;tiZ!78745Fa=`;g1Qac#O0|gyx5y#BzXN1P_1RP^8{d)6h7l)'
    'LU9wjBJ1~FZ5WkKNxw2>rxN?qr4?RDCZwvQd9F_q1Ug)N<FCSCFG`({Potyp|~yo6uwlQXSf~rn~NxI;d-SWj4m>D>gDTZ?5'
    '5v|P})v|>E)Bii;#~rEMmk{PquYNp8@rLHVut&r(Q%$HXeEtF7yiiYYJ#RDx6rXom`4-QI1800O#cEF;zXJ-mS<CSNxNOvG}'
    'nhLZ4-W1XFbeegrUW?566lrM8*8ist!dr2A>?L~~BAWB|~q0``vMY^F3+^I~sh$mf#<^`4p>_dHUs>5k`xv?24{`!3!co=sZ'
    'rD;yg>>TwWqm=Hzkg<V(HydLsaVJ|R#yg{PH-iC~N8!^;#@ZAlj>U8q1SY3;=9mvwZjo89Xvx&QxA<I0C7-K2?E{2-tfL!WX'
    ')PvF<*Wtv_Z%nE8mV|mSMZG2A9MUdpG8uO=7`NG*w5W$pETHZve+ZcYxt=QZf@*KgcO*?Lq}^uBN4MLqOa6w6)C-9{p%#-<b'
    '=JMxRkoNS=_ZW#bB*imWg!p@i{!B*(3;^UoCxx@a78@Bg&#A!cb=%%j`}nUOLW4eUbBR%FFz^H_s?(-mlqLnFHK~(!bE*it+'
    'Xg^16^B_*7OAS)<Esu=1Xwi(K}b{1!q@o%c-{^r(SZZj#dP!VlN%`cJoNR1lNI>spUtxY^6>Mq+U<{wd+t1vRwAu6!<2_>~2'
    'QPm~u0!sJH0wh1d1kqx_nnDW~|HGif&W*21^Jufd?P_->#ZGVGB+in}4F-p8_jh)Sx?x+(e@G!^#ta_ysK(_Q%t_q3+CiB>B'
    '%^?r8aDRy%WsK%3e;eoxD{IkGxGMVsDZ?v1Ya_SKlu|4iPiF*w~dI)^u_6C(?vkvwG{fsE;-I7vIB~|aJ&#vUnard>^4rsBI'
    'FE+(hv|1rv>iuk}H^$U+M^~EmDn?v(Yg4aT!Ko%-+x6>ffDa5`lY?IWV{%+ubHuE_hUZ|<pW}Y4L_P7rYN<M4Z&Ow5v2>Oxd'
    'pVp3vQaOe&!}Fl*H_7JL)82ExdGKk)^IOhx$@?lZ(g~4sd(x&?M)2nC-FiLzC~N@>Os#!8<3BOjX#Vv1?c_py62DNOJ<$%72'
    ';dqP@>*#mO`{blDo6xyR8wE;-)l1-rdh^q&$McUZFkQi2Rn=EnJs+W?p#&%?u=-6)NH|UtO;i_t6V1e5|&b(DP`w>rPyY)OY'
    'UNuKT!tTPpU5x52AIy<16=*q^GC9TDA*bbQY@sGQmr)aKs)o>uGlA_{wtboMfW)RX47gg$@%?5UyN$f<YfO<!CtcwR4-dP|j'
    'WXI)oGVkJ2(B$%9h*ZmFww<81_b+cTRZpQ7De{Xc>^Ut@ow~>6E*d}h8JzNj?c6WDmp9v};#nn5vBB<xAXAGo2h*(hP;rxoB'
    'Ug>4M%WnqaN+Hy1s!(sC@^#&{YpI!c-LB&iB%ila5G?H7^2{m|2YV`$D;sIQZ+5n~K8M)a0>QT#OFfq5%-NUOE<z5!D^u(}8'
    'fuh!xXue3X+1Wu)^C}-q!-kAPoFWfkgJ(`sg<6J+RNv;(u`h16Fw_rM!jpkFKTba48Jb|?OHk!#@;PC^=``-+EgpPlx=^`V>'
    '=}G{M5s>v`RxSv)I!)t9Ld;3xggsFc^26im2()VEgttGiLH5XlA@AiAzPgipDJ8zO_{OuK=}%g`av+sqz{LwrhR#a_06nv?s'
    'XYk78kOYa8XBx4;)T08V7~@w>_H%6ofG!mILO+0)H4*h@P;PPv+<<t~t;^qxNlN6|h%0Ll9Oe$+^NFu^s;Xd|KC6&dxe=y#B'
    'JZSrEER|D#i)M77!dhmJHNN6P4EA||<cPmNirB86hx8T<27Wb^yMwHo9xRJXn>(B=0RP5JxJ@2~rRRPrdZfLvY0s0<2IzApI'
    'uIC;PhgyvXkb3<-wTx<_^qZN~s|NMnd^5e+OHaK;$30~!_G7D0y$P1Kn{k~+X-57Q8d=%HUraFZc0yI}R<_Cz+4<bX9&c@I%'
    'Eex|k&7JL-Ls_|^e*t_uh5}o7nPlO*rwi|nA?K~;Zgkmo>cJdWvAXLkF&F(H%_G7Ls2*!>SZ2Ey{FHIgX9Z(7WJM!HBxVc-H'
    'gj}>Rr)HJuAU&w&I~z2kKEx)VprKC79#-k5-7uy^Vw=+-zEJVrR?2o~ZD3qr_gIw6|*kZI2Hk!)s_VfKT@J;N`tt;U#KQ@2m'
    'a&uk80ltrs!Lx2L0_3g|mMwQLE(OB;{4#N(l}c?(MK8FXR?iT?`Lq#iUdcvr(nz0pjrT#-}nP2JRMiR3l`dN8<B{leZgE!4w'
    'AS>(Qf95*m-Y-PE(<CNa5Y;`@ivS&x6*b8dCJwdHqfiZlxZ&7aVD`CmE3-4i3Zx=DR_a%~V*UE5rWlI}+$4EH$0+%&3Tz-@@'
    '51@yQiDY&C+?IG0v1g=SwWxPV^F7?A*vVK(e8<WU?5*jc9&@PY_aMO1o}c^zd$%^C+PAlNb~ZL57Cx<&5moAKIa4eFu@|iCI'
    'n?8_4Vkv*P;b|IeE&;F5bg>*;@mR6eP8N7wWl@bv|Xqk`7V5)eODCo&@_rFQx6Ne?3s~zBP#5@Sqk-VZY6GDrA`xjnyAM!Ts'
    '9%W-mTkk0+NJVxi<Iw=Z1iJJ6Mq;669gAjz?74&n@hI9-LzFi#?>?-d-rf<&`{$AocbI=Pc^kE_=IsAot+yBFPQ=#}5mTVR%'
    '9kLbNaRe|}!k6RQ?Vx=m0|(2g)8^~RfeORbg~^r~OlOHIACNa{In37N+GCRp6J-ntcVVEzj-kBc-KvW2nckOj=B8uhTP(Upi'
    'j3U|PLV|)9c+x9W9-P_xDsRt0Ws0V<vsmIX>;t;~79#sFn3eD;jpu<FUk2f|>3V`0TQ<Qpkscu4<dbXdQ8PpqV>b<qJqzb*t'
    'Ydw~dde<Y8Pw3&UxkjQv?D-~GqE6%rsVBG=Y`X4j`(egZGF(AORC}9#^+@*jm_N-$tnK2;EwFDFGS^-H8t@I-2rulxV`33^k'
    'JEA=nP<J<J}0JcbGH~F=CpT_d`0B8rw;WLm&$k(!z`eUn0h63GZq#X72j`(jaLu%T2ywqcFjA;7X+KHDI0n98{bjjEg<%Y+n'
    'u#xCi{Ja-pgrefQF=g>d|Z)xr(j>!|w`>vm%rv6!e~-4F&a7Z+bs}2KlhrKpQdjN}60zZF<yTJtrOYuB}D=fe2e;lJzqiW{j'
    'v&@3t-KyjTlouCgpQpa(rIjXNDkkNp+|`!v1jRG|kmQg6xXmwL~hKDSyK$|ms8UwW>LND~E7?~<H)mq$Ro#d>UElePRsJ=>6'
    '3wti;QY=bIN&t0&vJx*x^&HQUpR1Q59dtJ<%eUzm8WTGgsw_99#TVy=PZ1w3=F>tJW`hp-OO^Q3><%}!o6Wn5`w@?$^pMrYV'
    'uE$*%q8l_|2jJ_@-r8W1N7H=m43C_{u=*QP?t$LJv$&M|pi0wQdp~U(#bbzi`o$isX$*(OOTF(3k$PUUC{^l-DHqec9WC`Pr'
    'I&g|QLiR{r;1HnKweC~4%FEQ8Ks2gl}RG?ZVAM3-hG}NTO5j85V7yR#oy@bXNXJU+QlAU4XY>gd@Hre8Se9+4fQJEDtbA!`9'
    'ML`TdIldS8U>5k1J7vMf`1vQ%Ych<+kW)$f<W5KE>@@J6y3@b9tZZ4WHN(g}r_K$!$F#cX}G9^wc><pBvMGN_Z(>Da2KDacS'
    'x8x8F|Q#&CPLb*XhIwlmh^{yYL?VOKogg<RW<fJz2e;D|WERFzA;ZJy<BZ)v99mPhP?%7bZ>y&Cp0^e8*VPGg~``qj&x8O!)'
    ';ILKd42|WesA@QtGAmqYgovanrGTdwN-v^eLN=PA4iQk@tdbURa8o>jdIPZ3JQ}1(L26Pv3ceSRsFyyzlR}-l>gki;@uaS`v'
    'dbX9ap<bccn9|L&OIK2z%}Au)!rQ)BOsweDs?4#Lw|VPQPhx=_sO{l<NHSd8kV?$u@$(lux)WUA@U!+l#-3#dRSW3h--1W%1'
    '(n`Y<vhjq*E5B^i3*&<wYhiYvWCl$i*E;FX-xVUDSEiqlMXfBjxv6Cl-&k5*8@2ytLxd$EUXCDNs?UM)Z=|yaKx*_$jTYND('
    'p_zoIZb^)ezZGuN1APb{Ud`4?@co@P)TS5wG?ZYxO0dR@Pf1D%6u1MA>2wxQ3(42u9hwo+I{(gx>a!tzy`&X6V&tLhnqtAf9'
    '<0L<9M)`d5$jp{AWti7Vi#BA$A0OJd=iQ7=jA#Zb>N5~ZAgw?irJE$n#QvWNYs{&Jpdi%oAMqkhmMZYn<X=eN&N)n{yAn!;X'
    '1#GWSVEy<|2bk3-^Mzd4TQhQv?kqzsaZ&__)!?UnfAoaXGT&8hUuU60#Kfi`&5&3OOw<trsQocv8cyn0yKh><){;<oJFDX**'
    '?YGm4y`@@x1t_&}lM>um>Io|XA?7FxnG<Zl$O`eD^DZiK9|PBW?0Y10dg8~6BlXUP%y--|?MkhoUfC%w&ZOY7*_Af~+ZmUmX'
    'Id`7o3Drkj>}5aTa;68ss5{IDK0}^OZ;Alr5=}dzPmx*@nzo!kpiXOR&mrjtyg|)QSbDOPgoI8ikp^R*5M38z0$h4K)XxmoQ'
    'L$g#I+kdy##2xe93tLTN?1+Wk2<<;PXpL)LW8M@9l9(aFwLqb()KMqJ81L8{|!KeK;(#hr31NuB4rVg$zgPL56#3Pq6Tn>F0'
    ')eb)g<G?DCZ>mr>hY;o9vopGoE>qT)p$+?!YMiRC}wQqP;<W}@E0cqF)LN5I#J8ug-1o6*}rXHj-beov^#1b4e2>h0A|>WOK'
    '+Aqyp{sp(}h-14b+`3hq1%}WA&Jk`C#Gh9R)e;od^#a$r7y`rY|-cC!sMK*?WD@t1L*6k?j327IV;{K&1u@|7;u0E|-3+lm*'
    '$unE(VTOCgB*(l{(#!ckL%p)LGXQT~?Y(L3prOFKa@nFDuiWtx-zBaBebj^e_ljpzO)K^4)yq($UgF@2m`RB~swMgvQGUwaL'
    'TG`7J^uwFec0Qr#q#Ybqi)j(4oVKa1&8OUchUSGXy*0G+r&lEA>Vi@Pqb!vt&eLxEa`=*XF>75L?5I8>eWl?X|W!##9Q3=3z'
    'vc{!j8p%F_&%^Hmw)<j@5>}I#BO)=vCUop>HaWKFip|b;^2XH>0%Cl`BXttA2O+GUT+E1@*4*%H8EFA?g7luVDY<3WTE8OWV'
    'z;S1&`=TyIU`G%AT-)4d&-es#s(Egvt7(t2AVDr?(Hs{{4Un9uf_Na2+lU}iO={5j>zxMq793v{q|3ol>hPvO}W{s2Bj>S5M'
    'vRq^m){_YU}RmkK@&8Ww;Q7=CK4WP~Myy6vm#jT`;ZLoHAF5%XRdJ%q6f?z5oI?CAO<fJp|XQW=4Vy}eVj0HLM7RQ8obWKlP'
    'FDd;Eq_F`r7EgD#xF&Asu(-AicW+pO?TjHw?nx--xJWz^zi_el)Er5x;Zj=qjkM@-y`_3lkEo=$*Vb}=RYNl)+}`zwy<0B!i'
    'tFJPN4;IRnp=774QXO^PEG8QNjHA^<(Fs1aiyMOFP3@>sifXQ-G1!Rwd)#&l%wl>a5`{f<F?#+Pco@oU<)^RSlmOs{QjcVH&'
    'H%ii9>fvl|AZ*-Y+2cjMS^6*o*gESxmE!wphEmu7cXjBK0U*3c#7P4dEewn?*U121fRZ(|SSb*>lRM)F5`peR^dW1t$`)*Ng'
    '2<c$J=@-Y@1HZY{-Lf~)9KiY45o`u*5Tq~5hGU)6k8<<>3P)|vAzGU^p4_9CdahsXo#=6v2$b(q<6M)U}cZe}En9EYLz%P%I'
    'ut&WepHtGe{-qN_(C>Ke+4d2R{)U%D=maS(L*3Q^sGV1N_!$Gz!bXm@ay;@8v4=r!KAq!&f>9eOw2hx}XdcPR0SDBkZ8mR|Y'
    '9u<w07wH&MFH>31L%mxOsg+aMyS3rnWh*Mj4Grw^q;}uYmOK0V<4!%Xh6}&dGymTOc@D*hXDTVK40^vzl2pT+Ch9>wmwQX`='
    'J7R5aFeJ9*T1v;p_q%k+fm;{8;;i$DPt#XYsdd5LF(=8yNun2Q<1x4?XkzH$GzjvhSYn;4_@|G_agflR0h3YCRzCX4EDx=dI'
    '&y<q@%et)cOh6g08C@iWBCgihC0>%74nygMoJ_u%WTz+r!#}o47l^H)lVQyH^M5okEIhorHwTMl7<r7n$NRIrS!G)PwWJ+&5'
    'bYKf)<Xh>?L+xt^g$J%w1J<3_!NGq@APHA1Ej?%#Xxz_ZeB9n6TPo^@C)xWQYX+m!bZ_yol+##Z3%S$ny~+fAJfhu?qy{V>-'
    'Vwo~ssbzpAU<Eb2(;&ST!5`Z4OP9)Uh+Z*r_!)H7-rtlcUXC@{JJP=tj_3GHmNT6OqO^-gnKx&Z(5AJ>P$tU;egqt}LX4#3R'
    'vmzyh9t`r*bvyJ6ZDlO(?e70rY+(<HXN4}l2DddlV|!6uT*12l^dhK75Rynec*fNpe~FSw)BLDJ6W68Qf<hYW&3UaS3yX^jH'
    'KyJ*)O2gtuceWCDDep6r2FLl1IixU$Cp02#{hzX`)If5M4atj7>Y$2DmytYkzZrm&XVKq?)?Z+px8V8-WO+jEk?sD8u8Q%Mz'
    'q$OB={2LDh~oNIAN$)jl!Nwy``{;)MAW*D7<L_23Z!Y*6u<bn;B${F$NtALM3etiR%EoBSndK|A9?9VBNiYpV%*ca^LUnu@R'
    'l&PDDt-B9G#3!A)Ffp3ohM(6d^(yJ?ZP56FA`xIpZkeIJOS4wKP9#g=-sUQ}T(1@#C=9YNwz0Y5{%N)`6J)LZasw?%km>Fq`'
    'S$b#L_fd3Z#)LX*m3pH)wVkRQ8QrBzmniT=p0l*zdx%>C;3&!1dQ0I#Wf!@T%2AP;p^;n*;+@>HRlhnNV?-r0R`je!~afQlz'
    '^5lmfet7)jupFhQL+!!DGWGwp`)+|pQIE-?C+lWFCQG^2n}q+P+@pqil`8Cos3)`=4ks^h9VcEy!r=o;w)=ofy~Tyvj_XNw('
    '@_11Aif$N;7$%YZ`@}gSE5)8W*PM;{@OeCm>s^n<*CfEoo&UA?amipe6f?3k~qM!r&`Pd;ywPsiYG;hz3(M)nr|mJT)AN0W!'
    'xz0Q91R(H42{B!Vn<hj{jmXsLmMwT41J|QHjD{Aj1`&0|+yC?w}2x0|5bwmbeRKxcpPpn|ij`!?oLAe|r(&ljv3?#{-(qdGG'
    'e^jfi`aJMJQx+t$TdW5N{r9Y{PYQg%mnR0mi9dQX0E<8eU^jiHQsL!A}9knu_s^@yB$G%N|t<X+Vadm*j2WDC5dMGI|Q{Vnj'
    '~-P?<Ht<R<&<iAUNPpy{ijG)-#UIQ<F`!xW)`%27%c82pYzy7N7Yf?(1w&Iai)<%V+{6se*kz-q5_+mS)+*6?*B)32Kq9E#h'
    '|Gj3hC$(Skc@RVo?ENC6Ua0)%N=ZY#suuRV)U#=Zk`G~Kqm6fWL)2U3uP*TW8uh0h7ki?X_u{wT{LuU4lhoAne~K*s$~)M4u'
    '=~1Dj@!1!jFY;&+g}7CU4LXtg?hWt!U#}rSV}7+x7a(AGEIqkL`FT6vevP%=cV4#($WIZY!S8IqM#lKKB(L+E`_KE5^xDyzV'
    'I<)q4hxQUAOnoUSxxwR_aX<@9ZB%RY;V&yjx#{V!Ht9J@G@Ypu*lzPQCASJMA$Q{{i+aOg+<`sHNMKhk6)@vBf2*<Sp^FTYP'
    'Z=aR^WOcnXL+>jUs%Z1Cboy)_2ZgPL=AR)tWeSkepB_3~3MI^t8@FC?*5JoR9B<*YpFoocoh^%nLb>w3?hJ`Y0gxuISy#h$i'
    '}w0e%N_^NmJ1KkMdV%$%`JP>=%Qre3b%0I(W<VZsPu`RVmM#dahsje3+>!H{yfP3HTrCy|`vbV4oq8|L{d;T26HoQ+j?L9Z9'
    'qV?=&80y(l?|!feOCF>`-X~%yExkdD>c_xzG5;&xNh|fzi9IFi?T4sW2>0|-FWN{xntFsje~$ipPoIh7Kwi1`?C0mET~T5`<'
    '5Kmgw@~v70vvJo9#CpGRx?2F6G!VQ^>8P|js{%IrHsb<abUL>JdbH&U2j`Xy&cUNF7$98{~+bwS%s+=eJU;LD6WM(|3M*J=c'
    'PRxZlW?`PaE}WKCfprE$-dNc<=xq^x%_EvQtmFu7|VAw=iyR#E3oyE!-{3J%DbfO>iO7Os?!IQSZqQve3MmrnQ?9b2Es_ZAD'
    '4omXQ4}5at$coyDFu>eXE8QQu77y?ghwKraLJU}WF%AdOmIv&;f4r>IQS+e$$_rPYiG>OIjr!J>6?MeRPMH^F`W?B}?6YNTF'
    'G_cL@+Z?Wb>${EsGNw6$ET;LuW5!{OOUADH+Eb7H(xL@R^p4uwzegyS2i@j4h_0F<MJ(7GM63TZ(=DH_i-ZQgbR@W3)6ZICB'
    '#!2dB4R>Hqy@%`U-bU_eh`D6&fS)LVda7l;2<YkdAsA{L*E@^Go<+T9%<D@)<@v2)-snd5E>($o3rma|spm;>HUIA5l$o=r5'
    'pTDgn|j+B2Uk2f?pe`d?<}(;GmXn|{Tw4q3caV#csw`E8^L!eWtzCBgL;d#{}Rw6^*qp1@8K%_b9)vwCUy$#W~enY_M@ryL*'
    'bRZVXoU5@_+y52r}Y-L@M!~^DP;30Ap0&sO-w+OO>GBLhXO-Q7ux>JFHjSZbtlNjogzf$z{FWy}jrJSO0F>P^aTc^q6u0WD('
    'izQzP*zAownio_Y(5toF>ie@{<U&sAiFQ7_@J#+ICV+v;V#{p9TS#~-EBdIk9qoawYu9;%5n4!x&d@I4iEKcn%gFu`(p)YPk'
    'cMGueuXki|ocgZlhlJ>W|t!%BAEx}F9aQ9=GSAhG<=}@1M@)=Wx-p|jUxmoTrtnwM?RRnvv)m~2O)m`Wjrj2<%Gv#zW+zDOQ'
    '0})~`h3U#pqS)JuX=M~JsO;t5Fn6QmlqsZ8VjttFO}(dlh!46O26~l|Dwjq{y}GZVDI10=H#8V6^lv2jUhZ~2^MReD9`4?ca'
    'Ya4tO<V_85L(KFiK&Sr@SZ+@&P#dhxtLrw%$pdOf#rPETN;ZsG@SuU9RNO>$i9qiz;yQU>7kcc*W2|R%P3Fm>6DF0fA8*|##'
    '7XMuysaE3!{RgdzUU<hIsc<>C~&exzr~`1c1-l<&FM@#e1X{hDvuMw{zG`B@HR>CZxA8ru?|l)Jv}Hxy!fDQRbPgvr2yJzH3'
    'LO3BDZETc9=9{8~$T5vnhuX>7ks$_jznjqt6V>}N9)wBBAqdW%X=UpwRU4ET8_66P~qd2?cpYfr5_<;R&!UR%u+_xJC-^WPB'
    'f0QWAJNWHq(^oo*te(+J5(7Wepf27HDiR#5On|nJcnTK_~3=UKN7Op-%@j;d0_tq=r<+#tSITZt!3X8q}w&I=Nzx!_5$>q${'
    't3C9Dk7&^mUQ!FVyWB@fsHmFhcA9(NTUkzqC+ub<Q}4--`sS0*PEXGeci6}f|DB$333zszE5}tU?HS9^D#yF;{I{2TzC`!32'
    '>sNnyWK$H32v0TvSj5Ke65(SUPj(XDD3^1NWI6}s(RKy^6>j1j_D!%@TKpC*XUW1r9Epc*Px}+DXv94p6Md@9Km<VF8OJv-c'
    's%RTE!>0Qn4rhWgk4m@Yey+K-uT9Om{vnKHv)YZq&%ik3S}s_4M5XKXs^gb}ABG@$A&|wt_Y^_{lV58CvZwE>CgaK_BwpTLn'
    'H(h)1qyrrtvRe-P69rBLsFprs+D-u;K4{T1W0hY#)dCQLl`*+VD)4OHnw3X4y+#Tz`&wzmSwuDa>Uj%+<+Zx2>7o;*pMTH)='
    'CGtJcFvX4{m4EEDb#cFPm)Wf=-k$SaAao@#`lP&w45ZP}u_A*j$vHm{@OG$7=OXGpJa3}e7?>&6@e^yxFL*_Y;eD;tZ#AN~M'
    'ZR4id7ItZ^>6D!>>}OlP*6nt<m%A0y+m)D2?IrBq2K|&z^&HJOl~NDES1k2lc*Sg=)kEw7^*o)8Kty6MEA{ICHNi@vo@GeyN'
    'IoW`o{cz;xxYfP>wSQe@3YVT`fw*my>0OXmE6|$7E(_<<51hO1>g1;+bH(7!~^hji$A1(B`tYMuZY{YU^_4z4rSCkJIh7A<S'
    's5T>1_?VxV)ejN4-ewWu#vHdl_YAxZd$S614;O;Nkx%#Ap6)#`YIGJ0SCf))V`;?laCqO9OK1iKPwe9k=3~Mnn4<yXrbmtK5'
    'V2TiCokgG5(6JB4Sb@QH`Rv*9q$F0Mh^ScpALY=2MP&W03wmvvH)8tSDl@qyrzFaADMqTXM3cKp<{{)g1t0f+(atY<*IEqHK'
    'SkZoHqj)RXswiTD*0`&IOP6H*#y|dw2C6_dY272Q&vd5`MBgNi-%f((S^%fQ(mhh;<(&Bh|tz@Mh)aX9_^wZ3SeD~$Q=Dk2d'
    '8x;=&)PrPpXUnD@XPWhlQ_rd9d9>aaTU(am+gA4<$Ur@D6Z}U_6+X>7X@+_eV>7(+4i@&j!+U}Fy}hUld%KF%TXf8_30>k8T'
    'o|7oZidMfB%T#|4XPgg_5ajTTz`{dYa1yRMZF!nb-O(YjgV~=g(wAaabqi*dfVZhw7o3U`{D7E$B(t21=q8jVLBCKB=(q{?8'
    'c?Ie1z|EB=r^+B09BX30#vYTN<0fUTUp(?^9pgFQ0n;6xYpFc{00$JzeYB7AG9s7((i8vq?O`#`v3{rLoOfxwE4-ueZDRW9q'
    'V=_Qpop4g@CZGpYP8wL2RTVh>?=<=uCG?-^V6Qf~pWS>PIGwGy<ECHxV|7RMyTO%1*Kp9VtTl(TAv>rZh7)3)F#O2BP|oc(M'
    'I9>MgNzx$3jJW1en{wBViyB$TnZA?t}c6aeSh8RrFr1U)Fd&5-DcxBWAO^!P*rpoW4nxk?3jQ_@Mwaa{N`S%X?Jk(nhdjOc!'
    'QvRsyBnDX;kBzj{`R%<=L!nRYsr7I%#m%s7VO<Yb-QwMWY2+X6c=F?u$3Nr?{A6cphZ|w<wv<w!q24$R?O|yzdU%CztG#QDG'
    '}}c!mwLXoEM3AjhKy`<aU8n1G__FsR1){fPH`V@XQ3WV<=C=?!+DP%Bkb}5FU@7}Q-`#};=8z}t~X9eE|&IU#2#`lu&m)wFF'
    '?4+o1et`fI6qRa4jQ8Bcp&ESCM*u&165Y#nSEZZs$vB<>PxviR&2_4<F;oTM4G5rmQzcN$xwmv=>v^3l;es>ZM3n=~CVM8Ck'
    'AneEMmTVo#BJpJlTjuv1)B&z7D1X>Hmp*Hb(!o_eQ-dgC>#j5#h<!k*<wC8(FiEYGg&)i%Y=a`XGXoO%z+rQXAA)Z0!e_OPR'
    '&Tkbs$t!sE)@;qJQ#|X%?v;Ul$vYv?vMH2#?RgM`|4v9TZy;KgNc44oc1_UJA{o4m}>U~-&^*&?U**x=DItO}e4F9NE?FpQL'
    '&oXxh1>T*B8s3>G>3M!NaCZ6er=NZ*Y~bbe%#`)UC&3jG?;Ww1rl9sjLj$Ro&KB7&1lDp;nP!|Wj-uYZGO72Fv7JoZv-=t94'
    't?ADsfRrK(QR1(=^o<)0K(8b;FF*J-%mfC7B#C!4fMumPWkuN^$c8br?D*!uO9(WFD1V0iM=`&_DI&1icd#Ry}v$WSiIfNCH'
    '5%WR&3-x`Js>i(xI4pV!OB?2!mC`$3Ok_?|=U^G+VeP6djeJjY}rfl3c!`mY#aF#_JiG9S25Fy}t^l5R$Kri`?5$9bYLf;@3'
    'Su>izrQ|F0PAnYD~DYvDTBo0y25+Vicb0rk=r=<F1?hK0S%+p|@mUiyncQtVAI6>#npioM6tQt}DZ^pJZ0{?D+G_N_^8$1TU'
    'T3U)MhAJ^}~l7V`**sEV*FZ-#C3Uo6b(uwS1&xbwgd<s~~-HAwfcZ#U&x!8-u;ZHyPr$FkN{B~T`o-kigz#gW!K)tk?sy(M%'
    'Kk8+-)T_Yc%4aOs%^*Ma1nRc&7?J$*K^OPQ52XhPz5o2%iXy0I^4qao#(mexaTTzKDQ*Vp+5L>#QIBM|hq@=H-u*HsS1hqNk'
    '#T-y+iReMM>w{2xVf`zb{UwL4SLX=_}9Pwm37Mbu~2!1QP1SJ<H<eZoX~*pj(3uWSFU8paP2we+EMR84oE#HGQm}&o-Ot==D'
    '6E5FzLh*u(Lx#mBKAaUsbJ1@h>Mb<;PDv&?|y^Ccho$8ydW_r$9ZlBLJI$)L#oi?A5KCk?R2Ny&|Qa>bxG!lj8#Q=uYsTi~;'
    'q?j-Ex_$N%!hlgd%g<hK)Jy_d!&Vr`WJHY};X7(_p#Zq&<nDC2&C<^#&R8522j+${zoF@QaoV%Z6&xY^pbPyQ8%^q=L&pIqn'
    '_Fu7u+-gw(8tM)U*?cDTV3><ssi+bT4_d)4q%C^|cG^@PD;G_I$E{H~Ka$t>bEANEz<9~(XN$RrRf4tB;HB!$+D(X?u+)z<_'
    '|DAz)Jjboulycrv7xxQ;p0ekP{e7FMw8yXJvI+kL3x5C_x!B&Y*yrCyd;C~<?Ip#(B$2YV_mfBJ>4%=v${?ntF`m>DDK2bis'
    'K~u{Gkg{BD;nphtS4%F4~jXPk-}A!PUPz2`lu(+>DW+l^f5pmnkkFDF~+Uu;o&D~8W~x0+$SEXSAhF~o!^q7$#lmrJY8HRuf'
    '2CN(F?vo$a$ll%e@DhZ|O!*@3V&w|Ms`PJ^bvi?t%u%HMHlNPC0sUC+H?ic@UqiEPb3s>ZKHWKf1k)0*ZQeeoOG0xKVp!X*l'
    '(+-R?`q-aF^yC!eOP-}fN&-v^gb4~b`m^JXW<%{IN_x~~BAwu2mut7tq<*~&;S_8xl@-2bOt>e=}%85#%q@jRgM4hlHpp3~4'
    '@)~jPY&<`t()C=$3{>>MkX&O~_80UCa?WiDtB+TFaD5u`PszSX}E32hL<E1>tBYVHM)n20K)Vt^72OoX#Nu8+o+1~>3(Ds`m'
    'c}A5%?1^xlSGJW(6$z!iDC#}Vl;HmRKbqb3Z0JpJ7gOV<JhltDw%QAq_FzQsfBxrx-nE@a&k6OEr5;aUCGULi{=L9E!9!Noe'
    'E*(i>izX^q4+GYj?1!nPHl_uPO9uE_-xW2GnDm|sRugmiMNCMA2ePWYOLwmna|LiNE>hL{hmp4TqK?qf``mVy@09IJs48)7X'
    'fih<-W&O>YnJ~+T$zt@^*AX)cczx{_1m_;vNE@Yl*GxokW9S!eVpW{M7UK4q%3hp-b-#9W^Tq>rH|?#z(=O9M^-rcmBs0zt7'
    'sjtzEEt>ePE6s3*i7b}#OI`rzI@pq|smxc{l(AP7i!?7pQB@8N6r?+1k6y$sZQD5IWupU-Hp3#$u!|G&MnUufe<+P%74cXEI'
    'Y5Caa7fO03t_O9*3!UiRV1j#4syVzu3n|BTQD<H2;4A>w;Zthfd_k8!v^n6HYW~z2U(r5&+kbbJqr&3>22V<k2ziFlH+}^*u'
    'Mip7gpa8el(#kH+ywu+8-$FK*hkA^$*mb$puVwuG!Qby8_3q0~WB}gZA7H=AePEp1nv92()TsQ1zTQ1~`h&keeY&-^b>HLT)'
    '|N$^OPG4!eHZKO`KXt>e<h{7o1>&ru$p0}UQCGlYo^%uSK<4Zpa8e_&B|_Z)=llr{4HX$8L0<LiRNad%~fgZN`_`VAld_<-a'
    'X~=0nC74+Ozw=5B}~%v<h_h5q*F-xB{#MPY;N<^|XuM<uAnBT?_7osQ1WBy~n`_w^U~j(|asG_6l~cn5YMx%BJ~@fBklJWIw'
    'p^uiyN&8b%e|n%ms0Z&!kjasOtpY}Dg(-ukuKx#~13XQCeZcMjH6%FfB_Y3gCHEB(Ox>Mp#3x52S{3ijmt@1Jx5d-omy^S=N'
    '7d*t4|EYy2!rrvkq5I6UTMp_4Re3bjjdI~qoByK=##h={!?YDpb``^FG#ksIQ7Y+60vDoq3uNfUZnb-RljpNpQQ)Fb7(42{S'
    'b39YJa0cWGJno6A1iBeol%-3TOg$~G7or|8uluz7{T5OWxVMGOlULKZXGy(qJ)_0S3~~S8OOfB(JIE8@z7jfD=oee@IeWkV+'
    'p*t%mGzCI!^1=5<C{0BC0+oeh|CX(Un#(C*l@1V)%)Auc(y%kvx0lVeHiJAnhA<ZCk`?8_xlh2e(#=Bti9(^PZu}t2dMYpDM'
    'IckfKO2mu;(x@oqHkbeV0f*KlaKDacxq2v3+~5^0;~jyrr;rWT4)g-+%Y0_xtaMZ|rLwuxcD4TLazLZ~r1!uUUH|XU)_T8Ny'
    're7xCkh&(6&Fbm&>FT9grx53o4<K$d7FFYm#DdvNQ%{5kg}zaHF|_u&^@xsSQL?)P25-q!a<OX6NO>bb4T@OLejdMtn2-s|j'
    'Hy;nkG^vFQH!{2?>!|O+OwGNrf6C#G+{5Nv-S`8XgiwSVSnElMhj8-7U=6+Ytr2^P1TP+|$t*wA#XEw<7ZN;=RXQZCz?ePgG'
    '_V{c2@r;AyZQ!r|=e5*BJ1|#pfB)TwJ$d~wj6GvX<6pl*r%HU@<u`Kmnx#n)M?Ie2rJ}QXfsat;a&P*vH{KastkkA5FOhp$s'
    'u}7GHU{ch1h`2u1h4I(_v#f0ScwDXP%m1`_}#I8yVrhy6Df8;DEqIlpO@TPK%QR1gymzPmlWbcn~F4Me91r;%j|3=rrO3zz5'
    'A+C`+WiKW$0W9&83w{y<bE@8G=^_7CF7wucc<6_Y)6}j-u2%`rTlmFc?d@7|f~?FAxuMcC-YIELhLTN<HSbsl;}-FlPtvoZv'
    'N=){B?ivvl+v?rj;k7oy%nGxZ+%&d|<YnSIJu;wwJvy^7~vyaxTN2$uw`{eBbc>IE!(+L8QWObe;ta$kC*liB%tF^<}tC&Zl'
    '4)8}+R&&*D-zc)teWpVWU+{-bM_Fdo%R(7BAOUu6>J5YH!VV+P+5uAS|q6LyD^bXC`3l}svwc(K^QZGKQXYM^=b9NGZ?oOha'
    'K-|)h2={(AM=y?hVd_0harHcP(bAl~U#zLYP+=Y&t30dJUPoUe;^;qC0WMg8j9z$w)FWAVGLuUd)44KdE=Kq_tR=Z|zM{s=)'
    'DCNmNnGz<c1O?5y@=+@qr|M9e?X(G@r;)|!yLBye9J?<gXpi}_SEyQ%k{n1_^;kBATqMRmfRRu&+N+isF%`+>{IZYookY_m('
    'S7j+V?!}MO8%~CqmEHsLV>yn|k>&M}X)RHiALz>({a|#RxrN`rJIUOY8Zm_r^~-Nj-X#lNt9#8mSl4dEyfzP085#VquSuQ#P'
    'u`@85bEBaVBhP4zgcApa-{dV#4lQ9QTz&s<6p9`%B4DhK}yT`WfGy*4LPB8k0J>b*Jgiwej=Gr}I331Ty5SI?NYGos9FLW{6'
    '~8Ueg{7&N+Y+3_+>F-Q5-%OBka$2EX>XwhXs4<E<m^a2fg<xJzg%=M=VQty@W_`u5p>S2NRRoLNseGoS>5yoCB^^W`!3`&TA'
    'hAzlV!x^T`-ds$Zu|L2~$@u6^47zUsHB4vZz}oDbs4evhJ9-}X9zTlPe(P}0bcSDfr8xHTQBU}(_xgViurpcB<4RxeAlRz>>'
    'LC7OkcWcYv}(qo@0I0<uTVLI%s7b~jdADV+_?<YGsrkQq4Cso@s&zFRFo?2=(*f`l(6>uA(-)w0QCxEFCX>1@iav}3~dhpcb'
    'a;yWUT82w@I%Bc9f}e#pmidb7@r0ATwp(W~1KTTwLmo&*fho=}EGHCJV10^|rRk@$;N&ZW8t4aTxrZDwx{K=ah%2_exRE&Fd'
    'ZbCFEbFKq(mGzA;nJbqKwz9{Y`;N0uUv2f=J8r{^l=MNZATI?_+fnK@p!KIMC5GA}pv0*SqXlWD*Fa~#xr1w&~E4)xNY7j9o'
    'UN^aMSQjeOH$rAR1yWE?b4X%sS5eNe{mB3wD#Fl4ede4u{DZyT;)a!mfPU=03jcS9`D=WnPC4E6!;*>^^dJyQo{$EW!y!I-#'
    'O)nfFq&s_u|1sqCbc9P;J+c%pY-VO=CbA8D29=R<D@N$96zXwVvvqgx&R{LqeJK2z=@4Y85cML%XZ~)MhrUur;C-IIS@~sdU'
    'U<}lx!YGz(S3b@$}6woLf!)G9mKckB|CeE$@6GlVoxo5wC-COf^jB@k&P;8L}}*>WuwSTPwUCBc~*IJ(#z9Gh3~T<h%q-Eh1'
    '@Dp@3Hjtl*^~C;r|~!#Mb3UaoEf4?ESOA-{-(~@uSV}NGszW1!r)XTmJp+*I%tE#)g0VaeOj7p?J7a-kz9C1Ygu<Q!+BD*sD'
    'D{P-zip5F*bhF+MI@M7<o;Q<J#=z(zjkP*$3v4})Id!^ffoXYXYJS6tXp@4)Ic5FSiBOq7}O#ki1@vHmyklRwaoiF!@jA`~c'
    '9q*`iT4#QekafPW^m(5MtI*p1&xR1fDdkEJsrhN!4$`W~x0}(D*ug42+iTvk3Ul#d0ahn}zuk4@~ZeBru&Y06P^eNlh@K{ps'
    'gd*IARyAy?$1FG+Q8r_9yj9bQw8{8-kH7ne{QB<Eqwl1<_m4339`<@WexC5`1Gz5?D$?0d@700rD<LX4<#5lmE%!~HRuv3zC'
    'H2VHYijRaS=6h7Qg@}Or_=|WFB#;17pC5$9zgF|FPPf<WrERdu$+;gr)T}~Ck#7rVF%<J)8Wv3Mpo+mF{JLkCid>lj+uHbqF'
    '(L@7sqlTpnZ(2dnjjc@fch_a);9ZdE491o^1!-`B}C0{#n%HNvGcH3?7+?!CRa;F)oYoSXs0oN2m3CA+GPCj1vm$p53#oYRu'
    'H5=e<Owsc}<JixE6}{0MzL>E?l-_ecs9Jkl}+k9vSSw1BghVL}6%^h60uCQ^&I2N{0FQAX-%XHT@j!au7G_wjZt_1+F0Vz%4'
    'vGiW%UtbSDu8}7~2BLjkKyYJsGX&~*%_Y;`ScqHo=|B&DQ5f+;2^%V4SI(tyVC@1a8Us-ItwS7Ul)r`Z#H<s9A$Sqg|$z4|s'
    'd^h}m8+%XNTJB7Lhx^3|^sOBKar}0ueLUVqK5BQ7Nx@V?U#sqIEUDa^tw*)%0S?b@l~KrjP_C;NOFgXQ$_AE)QR+Q}l%BR;E'
    '3>l)%q#1iol?%QE#Io2b?B5Zgh5?77JCRd%`X5LG7xBo{vYRUp$>sDb^q}AE!gq!t>fagg=jmEMPE;}6$Z(g!o8W9gtQ*3Jo'
    'UP;mGOQVQ@GzxgnAC(jDDaK-~#nBkK_JQV$LFwdceFaADNnZatDw&w8I{rED4A318i|kJssf+xYM}_|7ia9`1q}iao-9jz?F'
    '|c@-cZLYsnjAwbvw=)jQ6Fh?aI?1rU1waMm1*o>kZT7hR?5bicT2{FA6e-qWW~0jiTzA9&;hxX+&L@T}B(S)%uzP|kRLkddx'
    'OGOktYFt{c4<ctP{vJlHk@`b2}zMIPXwWU7?$OBhzcsz9cIShg&F57~;z8<Cb8p6F9DT55Jp9uD5Q7Cy%O`83m*}00wyG%Q1'
    '-3Mh0t|0NW<;eFv=>jveQ?KVy?^#b|i*SD_wLB$W$IfH0?1^UBjH@2Tj%-UBvTaX0d9LRcq8`Ki9>NVBz2g%oWjNGpD<b0WZ'
    'Yu<;hm$p;u))0rl8LpAxoRdoc-L{P@;ZC68X}W}0ct%BSmul${J6)DGgHr()<bX4$Cq^K{qnNZzaWdL;=U63UWm@?@W{TB3v'
    'L>^XAtHJb)jwvrl|*r<1iPA_rE<k9-f@M74mKw;L4&03V}P+Q$LKXSte$Rjpa_Kxo%iiXYbxU$HhbW<Zky#z@O_r4cS&^9p#'
    '5Pr1c&JsP}BgZC^>1ASkVPo0i!-DEMnKbg>)>i7=)vIE;T|jRV?p7+m5QI1ml~)o_HvJlb&hb|~cCGOdl@5sK;zCJ{;148mR'
    '%dlhu`w!AD_7H9AN16=1Lojg<8?#a`Lb+e`P9_JDi^%XNz`-+3TWa@!<X!(iR7-#RG;4k9#)H}2XtdOOQV;aIGYsIgGtVshO'
    '^JU!ZyI0h9j4frxl-*N<Jt=KvhFx0EN$#;U;g#~;Jk6(ru~6^uKlYiu3<GJ$B)CGBvedga)bsmS_pR#|DV=#+ChBF0adWzQ{'
    't~Vi<+5aF@8#I)??z|uHJ=#u{&SS!#|~)-mn?0ocTL)sh0g=CrC$07#?z<8oV~moGa?bLigH;}IpgK{-sr~6UQz1V7jgYdG%'
    'RD>6UgKZDa<9a_x7sTyu!D#Qty6xGji8Vy{)mQ^-R8=Q_78L*c&7CT5KHD%TUD4lGxLtD=?J?g381_vXCUp>}-uRSh6PeaL0'
    'Fgd}^lN(_5n6Gby$g4RL>Y2{z8ZnXyy3IQ8C)k$Or`nYc$5@{Tw+Yw%T5jevU@I-A}V8|cMS?}>d{@8Lg6s%Cio%Ha_A7gT&'
    '5?+2ABvG=Oz%Va#|3@N$-xKoPC$CTik{#Ig^jw)9)EdE^UtTq!S?p0Hbz)!uD5cmGpgDtCB+owgT*WJoTy<n5FAA3ARy<bWc'
    '8pyUiqd4`(lGwwJy<_+sP}rkl?zEdp3?e)y?cPq%jbLq_ZN)}Nlc4g{gL#O1$qBu#ovKQ4>gDwHOvMbhqTx{w6!iE+2B(eXj'
    'Dx~2_(LtLlCDHxPd$k{3~UALNuy%!^g|B<74B$-!8eZm=WVGbhTr7t+o2v)GK=ya<=Z*hV@iEY-L#StgC87}U9LX$lIt1v>U'
    'l+}m%D@;6X2?LWw&GR<;336X6hCF^}33C#CVC+ldUUKM;UhF4v&wAM3!kb?YuGN@yVHKCRM>;a<DDr0q#-{5ZRW(V{QDuqb('
    '*62qj9P&bE^h3s!WiNj-nZUSd5XgOF6wYDV53<wtP=uEd^r`HQs4LC;vuC>-Htpk9`|9=5JH9v&Y;J%f?EH@)xLwxgCULsW@'
    '8EenP!JNgWVdWb=xk8mkOA=GF!s!yn!tqf9Pft6~O)SEI*Dl_%&-7^HZ)-z>AJ6F2-su>UCT|HIO;L;}f{2PQ<3fFKw>aioR'
    '!?LKyd>g>Q-8(rsp)hyasVAL0%`}I4+}$0ZA%<YncvKfsO;)M!IBGo3W0)QGvQlqxVUbUh6ls8ZU6`%Cr&4(L3uuNuF;lNQj'
    '@gWzM~^({Z6{H0`xY|vhM}~=0j@6MBGE80BN94UGEuJ;=ugI`W!e%sy%DbB6Ds2<t*`*~q>iFXJtd>a{M3^V3sNtOl$bBIXG'
    '1-<IRC}`A_UfpY&xk2re&k<6%b0^D%P%t<qW%!7Pmn59@=<%iPU3)^9eb7#RFVTJ$L;hi!W+qqh25kVS;KJ)0~b67f;BD6}9'
    'kO>Itr?2TKB6>Pg0_44&)q!NXkY$(uZjl$bBIXVIjL(EDN@g6f3@K3!VMj+dsu*M)*YV0T(Zb@(R*T|L{@6@cDOPXqFCvZtq'
    'emCb(^SSBeZ<m?p>aCL-x#M4_@4zvC;K6HB+v8a1O&C1g|E`btYC?5tLSW*m3NrvGiys1GIOth3Tm~#X#xzHy9Gu0i=&1_O)'
    'F7_;%lqK}O0O0Y3FBbWfB=}gUH2Xve<#hv<jr$qZkh{gi2W;yZ*q^ua*v{2^W)fC`YCXpVy5kFf!_Hm_)RV0%Z+z{BvCdu&>'
    'YWUSLm@j{ht#%5mX_K}p&kZNi(jAt?=a4tUl7wWiu=SYW_&+C^`bFuW>rxuXYX;(p<Yt`HY_pf_8tN7cDBcx^b0$CWl#@8+('
    'Y4a{@$23XV^AkyPxrDEDiNWPmc99GP3y8ULy7Q;^O@Lyo4U)^%m5X#i_<#AjHkS{;XRFdhqKXWusoItLKWZ_>i|ffl^0kKBE'
    'lkA>@vD+K}3zwQ3+6Ite^QJqUA8^gJ#l_Q+aETB8YhJ+3(yvPB+@wv^qj@QQIz<9?oXKU+oCX4qA6(ZSonY6ir&JE_!jGJ6='
    '-3P1A3O1)60a!Gl;V4cF??AbedavXyNg;!4gIFSQtl-DCm4sqjaxG~TJuTPnL$t^A}fGsZG#`X;}^&U9OfO1jK<6f@i;5L~('
    'nakVmJ$`5hJ=L<;lVR=l#M)XyoysLp533i4B6R4@n^5(ZXHi>m%NE$Crv`C-P0M6taZ;l*vAkNG|02oe(dW}izlB>_Ib;rTv'
    '3XC5#Xs1}1uj(@$+-*{e*HtYJ0+Ckd#E-E=?1->UhlCT^qy@Sc$Ze-ZIvp#@~RB#9Y#mZ<nl;=bjxxLWweG+$HR=?3Fr_I^~'
    'mC1gtKYeg8bB*Us#M{4_rL$4ldkEWtVqjmNPn*6MBVA#kkm!w-dx39(v^KO5TAJwx1QV-eeS&Uzf3!2qIilBc88cIaBQxB&J'
    'SSc!LH24{EtYJ+jo6y%;fN=I0#DW|-pLc^?4Tt#_|@o*JxtgoWJS--gLDt_)&#0@#yHdcDVwTnBHvx7{lUy>ZTM_(I%Qf|W3'
    'l2-G_iNy>Yfp~s_2^4POXlelC_)3`Hw6S({Gnf1N6gVdW}Sok8@7Ws74Gc03R_4R#hD68%OeyS6?-7M5o4Jq5;+&xxP7!Myy'
    '7jLKMrSi5RQCE<9J7OZ*qOalC928xM8|Uk})XO$~8-kv!XB;ap4||sB?M)Wfiw82JGZK5uasOs!=bVIcpqK%^+<Xf4zPN?K4'
    'W8GZ>w<n%7izRmLUr1$r{0`KSKikCq;(UEoJ!MC?6#~y^pvS1zL>UGJiz4>kstu-!Is>E;#<<*9GUzu72zIclN<=QB7^VeC@'
    'J$3l9DG&RNIqr?yOugKc`~e8I|Y@Rd5Y?y{NZ$yW_aohR?c4G)X_#t$Tv?TkZUHWwYKBgdQB}I*#EJbzTbfyorl#RgBm%x^>'
    '%y16(!{34+%LGRs#Gd$<Su&EXL@PO4?;SW)F$5eaz}>KKmVl9W7IdQoF$PAKNdpm$EB7I4kfV^h(*VkaTG1^<7FzTFemjV$#'
    ';yKZOl(=BxSu!%)Z=i>S5#BNISG72i&7H6k9z;zRQuMfcc$8h(xC}CZY!KH)Av^SX+nnUHn;LPdq&7tgJp;25ii&C!2@y!T1'
    'vN5-q2YS%I!f$giZZ_%x&G3I)3VdB1>N*jwb42kFygPX!_<is{<sinl`)&1l*~%0U1OM>D51|I++pXYwRovIo36lgY<m_pAy'
    '*E*vWOj6z&1n@w<8ZP-2TxWth<ar9!phjOEN1@COg`vg3*V%>2689%ww`vu+r!kJ9zDZvPh9E&*q%t@=`ZCQx-)Ct#4hJ-2|'
    'Fa7wrq*M9We<dd5JpZ_Z4#XoHgJEb$FibRl|(EDWE_A9^g<fiX`fhC1Y=PR+CSTX`u7BxcEgrTUc3{?8}YiFK0;a4XL;FMCa'
    '>duFt<i!$dt9<aSfaxb_k5_74HunU-3HBFQUFI^DciL|W9L-k~VI<kaZs9m{3l&Td>1ARtRA<-+PTcO(~QHs*5rdMhhSOOwT'
    '3fpP|*tBb3E!0Ur0YEQPhih8oO8LJqQf`01Zedro?x6%f5(cQE3*M10DZz`Jg+*tBJH-o(XpQ6ql=*Azu$u1dcKd2Efq8^#0'
    '0*mzZAmm-l>FX`7EZw;?VeD<?A05Mz?Ut5e2Ka5sqOBU}=*k}pSMioSg5SDIxOA(V{!6=d-rn{P5!;y_R}XO)9MmY{>>Y8XB'
    'YHH3B#4q9_~Y2a9xY2FvvK$!pEoA~IJcPF)w^>CvBxUWs61Y?bM}5P*!DEEt%P45uS*djkUFA=d_1lmtcCP>eAK!^W;LoYt1'
    '4q`E^k(E1%16ccP8xYb*GYgPi&mMo{4(4vGF9IWw(ok7aY%cW31wq;OYVL;N>fhiF#z&lElth(Y(}KTv<lyEl)PHC#s9RAAZ'
    'R1?Dg1fP>&T?n<|JsX4qkX+ab9Z=whTx)FaCnFD&G0TUk-i180v-7JFM$ioIUeQbq=6Z)dXUdOeg|ct0d|B;$lee(()V3vYE'
    '<S5t2|Jf>;}SyqlL=IdHnx^w3?uot&NW9qTjGgI$}sdM$*a)u}_yfPdf$}l(Yf5<Q)d{uH&K)n;{*CWenxvCk9%XeIxY>*4s'
    '>*g0<$*&+<w2&J|z3u5}TZx3YuMSGsii_*aLd(*!4WlLXrRcog32n|G%N~c!=Lv9q)C26H&KVbCGNL~@l6&1Pfd-3&`PedpT'
    'gk%~Kjf!gZ_>UDe=X;6OL%QTt#$b3Kf_@jFhK%O=I!Dh%QX~fa|YQ&e7%JL_3kV!FRv^wFD)&vOr*mCl6zS^wkKWT|IgyxaX'
    'EX5-d=v{ZHvjbHkI`Gg>s<7Bbj<**&Rh)qdghM5SR<#BI!(#O)9Uq=;ieSwzM)4@MTEuftwe43$rm5M3RRz@>6ezS4PT=ha~'
    'j?T*pHxjB+CKLQlGTG2DaMG^%8fO^SNK5H|!qK8fM9ZVorkiMvYo_E5zhQie$*xw)$u+m%@j0Scdx#~b>(O?>3a=92-=f<tF'
    '<4<`kAvRo1F7X^#BQS6QXm3SRV?&1Cn7@d{$@ws{Bj(8ZP<-2=(UHH-#pWDmbxzejl2*=g51myBUM|67b=CA8)DLtQ2otEs@'
    'Yq;UeUci>e?wwr!b<^@E_t2-4B^4$M7F(#4+>K98<#hI*AlJIVO+}h^&wu>!$LC;sy$n;hR+G3p)d}HT#<^uz=5zK=gf;d24'
    '|7s`<kOLr`C47br!p1m>ml~W{NH>7)PrQUv)m_~x`TT1R#FYpw{I;&D+>?~um;?F;@(!gdydRgw!623`!ZmEhGmFbpZL~@J>'
    'RhGu{HI`(<7TgUk{j<;OdQkI#)tZ7V$8qHKp!a%tFSXiw!N-tt?NpM+c+>U-Ajw-re<hr_GCXt(?7``oy;Z>^Yd?0qWgc=Te'
    'fQ%@|~@+p1>FuPiRi<2u|l=8ZkIcYWhcC-GcO76JsPfR-$N(XPSO(};V%=L>5iw!6Ex3(nv3y&a3pUav;+tr2_7SCp_tSE!H'
    '?U%@3KYmK{08ELn&vIxjqx|3$(oY%N6<A*SBf3#&A%-)`dw&%|QZbs;Nr$j3oz0A<tu3S3H6+$^-;S8M}^`Hsw?c2A*lf2bm'
    'GO|+hdQicDM&#u?7B)ue*;fL~nsLJ_2G(hR%wz`a?PP^suX>T4i@hOpM`@h{>3=!VZok#$HYrm_9@#DC_2%t}CqrB@zVdD9)'
    'Jq9+yO_Y+g>OG*#okU7W0{1MdsXyuLfG??bm`P%Z4Y{2CnTOncIzeF4Ai@`QX%Lickp#H<1U_h9`|f?NO!8~<v7?=H3%=pJ>'
    'e;TIv#``xO=n|gY33TxS6Oou21Nj>&fmRdXg7<X6hmMz@|<%zRZu1VW5A-SKvtg+p!?>9B+@(dSqq4LKm}i>jmo=%PT8)@7|'
    '56ZHy<ecio!!_O-2)szr9{*{((FRrT#I0xKKcGH!DJ2_L>S*fF)Oklk{JGS+Y%#v$>vnHrYIL%qLl#znm+Q7abT7Ny=!b*B-'
    '$3dS)v_AZ<IRZP?yQaOX{mOGT^7o8IB(%pb9Po|u4GdAk&84TyzzTeC3>S14BFBI5rHvxJ`FgKS6gMz+#hVi3N{X>n=lg^%P'
    '%L}=LWThz&tSkncJ?Ymi-woNyB*rtw2ECTpeeT$<V-kE@S^HIja~j)Wsi|-SUu<++ZU4rTi8=-ymSb-e*EoNMO~^ckdg$y4y'
    'I)BzA(<8Q5(C`j6>SS)$$_Q25nG<Xc*gZ#<9Z^@4xJpr*v${UV87lEJ?ZOh@5rNg0rgz7_gCGNo=F|=kHql|7`g=sK9HI>Q}'
    '1nZVvqX-3x?$Fkrf_BgCUG%R7iH6y@eI+(%m)K(j><-%6^Z=I&{xVgPx||wo($s{*|4bm`>%L8VHPpXK7EQqJTj~z&SCFdck'
    '@|NFR3SI(U#gJf;O2WERSeiz#}^POWw!C^@iVqTb4wsdxR?_4wYR`Pmk0yWv`fJB_go{mFQ3J0`;I)j?H>g@$QC<>AD*=FvI'
    'tZ9Mfn>|r#_{BGij@DBi!Gz(eLrWHp`YDvbpKFNW*cWs=#aua*w=}sOa^&+AxK3}hgzFyBvy{f15T2UEgUC4;&%LlsolBnlk'
    '4^RpY-B50Q0`srqkiU+oN0tV?`PA)?PD{$tieF}B*-X8aaTamM3cZ8~w>($xnR4_nl_wp&9mzgJYjREAxqN6P7G*)bW2lG-e'
    '+vvAIFVHnuP7{tdSoTE>Mi)1^I!>@SFTtwQ}6Cr1KgXNaXuHj<9GES!tM1CbUQud-HxJOcrb0JHk!fV5ckCVFLPbO*lGr@eq'
    '<r7KIbtaNKc|3SxQuwPQ4|wqEsC9mL?-V(3(^Uw}=^}<a=lk!1i_kb%?%gd84M#i`FyD3xB-MzPQd6_hAswg4CWeDEvaKD}p'
    '}b2@S82wTd+;udKw3*xt3F9;EfkTVFL+M-O|He=MJRJGtgDYV-mNJA39PWp8@TOuZA|4vrJAlz~g<1C1&S@kp&JWGQLA^zpN'
    '$BGkj3;3c)}jjua-Yys|W9_sDXYb8zudnW36Ve2q1!1eY{vc&3%$hJj*i~?Mf!pce!>Xo-F?dGq)S``a$Bh=HwXgfRV@Xk(+'
    'G*;5(<P*e{eKWg8R}UWLVlA;9PYl)FH`murW7er4=Z`Gowv4!yw|3PG-Rf7uJ9(U)dSeQ3f86awN*Pj1S?BRg&B@#KTYebC-'
    'myqt0(oMdN7Jl>6P;Zgu>Mm-=Fgmt<-h)t<$iX0`u@M~-k+Y*&JD6GVk>cSdUl;F?qJ%~=c@QPy7hJ<`_Z1M2{i24Q=XrkP1'
    '6Hvb(lg+t!Nmx{`kl^G(pc{B|3$GJ%-b3Sjym0uTk>x`bK7ffqBZ_ow5SURn(XHPJiN>6I<($)l+hMW{{bw7o#}3v|h-E8FL'
    '{+2Dsy=9`vig7#dEXVe$3{?AVj-%Fn!^w4FM>Zz4^5B5~vQiAiRP`2cz%)T&%)Rpv%Uxpw+aQ}4g;b3d^lXwP7i2aDVA(e~~'
    'VZGuWo)<MQeC$HEBxQcpf>wHSPlPA`r3}i#N_2dLDcz1AP2j<ei?ZdElyPol_seQ$en)3@491lZ6$|u3$i$9cp%ZXrV&z48M'
    'ccK9GxS}58+Us+jKhXwP4~}YgP+c&toj~_HS=Fc)D;U3&!PNumt$wv8rWkr-sAhz_^<eUL8|N^buV?OD#*VW#s8`PriHCcYd'
    '5S)Z!#(ZO2~$D%#Nrd;^u3Ecfyq9-ft+Vqpv>Cf!U^f`DgMD`55|;(*A||W2iM^O&u+I{`eYVx1<6`fkrRzyld)`@)zj4bYM'
    'o7QfI9|f@A=-gVG-`OfqIV9*Q;w@DCF!JD;l9%FEk?`M<D5)17WhotBLVbhkB6MyHO<$e)=Bm)Y7kJZQkYrLFXV3JUlL028e'
    '?qvEV`KwY-zn!wEDM^z~x5eXm$UPf>4ey8r$e)CWLp^rxSG+S`4ee3C(AN|Vl^9@cXq?!`pk&W@<9R}gO6OYYeVn@7E2vNWm'
    'bkNQ54*t^EE?mMT#acbl6F=QNo40pG+CC>nY4$+W$3U@B`ID*kV8H{vJtG6#>A)b0+Z*S#JGWAy1d5#W(Nkq50cf~TsMdE2o'
    'dPt~mWn1>Ez&ILUPJTVZ19Bc$4XD-m-4S;7hEeg)=oCkUdcH{6c6$(W8K<6J?v{1&*n5j+KI9k@jAIUuA>G={L75C+{Z5`oJ'
    '$bV9`iOef!`{M5(wgrTi=3WIy{}eRSJ$(0Z`>mpff&~Yd(VFg*sg5_H*F-NSLaA5inIu};;H9&hW<itc4tonAm{^MN~o(i);'
    '<NF4mt!eV<%c|9k#-8fw#H3@TkYs$pT|zqF(i|mq<O2dnrqD74^`Nd)&UUX@bzROYQCc6tcZihHz^f-WtoehH6AS^;po=J5E'
    '?S)EY{2T{z)lPQuOa>AChkG1O)FI3Z5oOYXsc1>6?Se>=vvT;7ji499?%%SXsNWYUisq+8XiXQWV1&e|?5rJmzbPkMZ-)+xT'
    '5zb5+L+{@_cC3$;$y$sar)x6TjqAN7Qm0XS@DkstGo;QQ5s5exVU2}}9J;r0Fmydazdw<Hk;zk&If41An!7hZxr^K&%d;%}#'
    'Zr96Ze(FiH#@_XGRWyDw*mJvTMq_kVEU{<mUttWKLX?v7cP)pC8Jc?LRgs=gsbR_75Esf9@821iclxI`0AB+4;0K*ju-cH}j'
    '4@Hq3VYW#liwn;Yg@=jjd8PtxV`$j5qy}wDoqIp2yFfJ+&=F-)zf#ZiD*O+_oVl92+Yj>or}Uh{g&8fa{7+Ey(Y-V8>nXy&R'
    'S9LtMplo$#f@YD&+q3QwC?xo_gC&a3aLeih5ca3QC|zx8svzp998Gh|h5Z6V*eRD@}mZduPn&$>8?SkR`Z#PzpJvmgCB|>*Z'
    '-uUWuJL%SgS|wEX>TKraP*yJqU`6{X%zBYX&vF1`}-4nZgxoVQR@-w=3sV$r<9xKqV_hZ(*1>7Jgn(|DnQ(|7ME#;tpNJHNQ'
    'H5>XXZ5_;h9ssH0PjU`>uSn}Nnv2r;|z0?@@`mdYYS&RETTYw8zw4BjvgbTrjCz+_%;yf&O!X)){lF+hw1<I;i3hfz^dVd-$'
    'MyLQhy?46*g{)QA`t7`2iMAZZ*WG1o%v-q&J|F&HjpHueQC-T*ch#YlunvKVdaG#@YS*nP+Xfy>z30WK*Aq?Iy=*K}WbFGx7'
    'tbQbHC18Xy?bXaWCWbO80?+u!8Wq`2Dq>sZF$Kwg@*r!uVrAHyox#m%Xi#E%g#MZY19Kbf`pgQ&GoH4Gx7Z^KV_nxZ4q~;IS'
    'vH(+`W9%Q@$Pq%Q&TLJD}l)sL(kaDC7QVw3s*+e8qR~$=9oTnk9*Pi!lo`?yf8$&;WPHI(eaH(a;54QeSwnY(c%RKz)i&LwB'
    '-u|H^o%*K3gfz}%WfF6zl8Xfj@vZsRcfGsk_A?t3%!P9ti3OepA)7=5ktdMh#OGM4r1nMXZf;F5}J?_{RlSF39=@>918z4(g'
    '8Sg5z%EdRmjV97;2M4fsd8~%}tdVcPmnyL3^Sd9-93pj^r2sN(MT5@F}UP=@y6?g9jsJ9GBKFI4qL=4}TB?WD%_f?$y)XiVl'
    'ttpgW$yUv<T#>fZu=f%>DMme=%>!reMC5fi75Cz(_wK*$Z0;%U+`uX@K##)PdT&Tuj1yXsG+bVReUC7K3v9!Sm1VdlOCLCu3'
    'y)lq*DR?QQ^~!)U4LY+jLsEHU$57+sEMCgN+Fy4w4pl#TV%pjji&t>OTGWTR||$@v!5=3oC*qWYwhc;tlTNrGEwjP=GLE@J?'
    'kmlgh|}p9tF5@H4WJHb8;eO0<y2}DPz;EoKs7no>XIjES_-t{Ae7l=7KBp<&2?OQEydDM|X0|N=|++Lx5}P>uonMS%k|aT$z'
    'AdsSrqKFOhoxRUs`z!&vrxPtqxMk8meRy|2U+LN7M4_dJ8EXE}(w-ORwr8`L;)+wS-TYowUji>+q(Was5@+bKo2_4oD`CP}?'
    ';Ipg}To7;b8Vyn2j)>%FD46U5Kon8~Yy<tFog>&itNr5Of5x`(gHnwxcRUGApb(3Uu!rsE-;+J23xwtUDva+&td(>-PPsKB{'
    'XFHy;mtl2AjJMZo-kVBp@%FH%Oe(4X`NV{%_s&ec_m1W~b?4Q+qJhNIR(dTXk$S;$#?7=mGvc|O0>R#oKNiMb1F6??GkXb=@'
    'nik{r?IUog;(g3Rm0nx|I%m4D=@}Ny_>(L1$%rqe&eIn+6?1PT&m&*QhUc{>K%&-R5RZFH^$j}?^2Iky;@J>E(D>MxbAG6)S'
    'HS*Mso9tpL=`hyCiL>x6{z_Ak4+0`X@%UVVPw}?`2r7k{5c$%${#xjb<_G?Cb?RJ%zpHTcO_cKrg;|MS~B_ZWZ_rQ7?sjxKd'
    '|$5<(y3_fE#=Y<W9`BG41wpe|`A*EzHIWt4h%mu{n)aeZCMrQk_$v~c!z=)Hw$KIQiXw?}&QgrQ(gCDpm$C-EK37D>JT%9)F'
    'xw<kAeFt;_Cuvg!%y~QsL*jt%6^`;4VmTMvtfw#LmKudS_h<dK-yWEoIlykjaKDb9ta^PY{T>Qw9kwgC&t~@Zbbq+Zy?Lp%)'
    ';_cmObZv&aVu&Q;tI+Wt)}pm?_P+db?9QIeY{oQ&x2DA2^WEnepa;n7gYED42ZNn$qFx3KJT$2!g-tA6O|Tt1%OKS<4SC?iT'
    'N$bPV63Yk>UW@9CmUEa_f9>;xho_|abW7bwst#sz;5k&lzQbmdluB2p7O0Z!re=lJu}!~@UvsUz1}v}a5D>|2&Z9At;tXb)C'
    'oY@*2ny-)BecU=f~fxU>Cz(pJV6llO$(v%B|gQt33nK=YwyOdddN0@g0}KOuf64RUeo(=!K^<c7NJ?{(RSQ`Jj{`s~PTP*bm'
    '$t^ndnjAGnv`@b$>qOP=F^U{-MFg)HkI!X4pIjv%N`<*a>h-<ojd-;&{O2&WIFDK_5bn3oW3@cB60f=kh2fI=aG*k&22C-?r'
    '0oqBFs?`F#0YI|W<@3}jO`y6iVVXq!^EW<VDU_AAJd*JZJl8>A{i>*OA01kC9GsV1NfjJ6*=;?c~AU2uT!9wodR0p{DfB51I'
    'KnKw-UI@H^13bw^jHTXkS)*yO)YDqZH`DiYhI~C8-R=V2;OgE_yUzi4a1Af?!9Wtw7vXB|A^3Xa>=ja|@|Ju1MGS^TTU;39J'
    'd8~bds1?WY)S)M!2~#TNIs;VP#10K?BO?NPdy2~r8~ia+$C6;mUluomU_z7o3`-QP{Y+!+xtm=;RRA}PhRMQLEkV;J(c0xA!'
    'n~hs_#Vlbu1`ia5AQ6Pq=-1RMVK=02hsisfTS&vRD=C?zN5BLrM4m^_Eu_7Z=N>o^tiBr>uNya`yJr@R>FB1}5tLJQ!?~vsZ'
    'M-nooOP-W*#qv+#mk`uj|4fD3qQw;k$1pexh`s+Peb<XGwnv$OZ*!s5ISasa*g1Znx4)KjkBR6;N0>_P5s4|01@)Y#RWlcDY'
    '2p1Rl#%MgU}dTv=G#@Qq6S?^erJ$yHEb0};BALj%|OJ@A!z%G?Erj&ZJvq?a^rn-)EK3wK%;bkF2d>0EhQ*TiU?P<s@tt>8l'
    ';XhCg^>kM6`g$s#(V(*j!?!qhySulyhu^`wleaLhrw<16dPeH~Y^L5elsYJNWZi4W+?+_sI;1zojGuru77}2o+sCIl#9i<~Z'
    'fQlY3@@2_=;}==@~oyaU>J8-M!u2$<yh*O>KQwO!G52dy-a*6ITOrAJpPBu)<JsCYuDXupq_%9wnbNExlHPzs|Pu~sr@)er='
    'AwrgF%c)zuvx)di_XZZyT5gClmED+4ap$_Vq$Z(7O@<y}z#MnQgSQCj;8~1&D0X=Ep+4b$08UZ;MgSWn6!-x4Y}_RF0$Get>'
    '#CIjJk%LZaSS{)8777dCDhzxp)dQ`ksAHrDd5DXS;B7v88*BK2?>?PiK!YWCC{$f4W8U{{5`iPRgYc4e>~g*<g4QExoOkBhT'
    '23+|0BKV1rfUejXS80ba!2$e`ZIgB>NFEzfKZRi$=whPiygT2_s6{K5V^3ikh92`=*JX>P##x6$S7au+ZxW|kE?x#<mMpRE~'
    'oVRBMz1-L{Qg40AUuO2y(=EyS8fLpP)3^U~g6;SF!TVFGM|-;Rl`}5RK79CaJ_3W$UBO2qZVYfgeY&F0o#u&)hI4wQV$Vdqw'
    'P}Bq+3SjW@$CNoKC~k5NuRGDQ^z%9Fzwk816~I)G<zkq<en4@>ah#xa=ADM=zTaF0oSfZqf0P@PX__+r%#vU>@`<hbTNr}xJ'
    '+$jd8riYtxx&8ID@QcNMQvcSm^cJ9h6BuKIn@Y)XliH5?bQyxJ?lkfOmE-nWw4u3E5`y>6oP6rxB%A8yDk3R67s$MXD`gD@$'
    '?etxoxynC(6PF}ttl7A^Kn3Is){*Z;Zt&K{D?sDuXJlxyeHMN@;6`K453X#2rWy-zXJYmMX`mlWbQ&K50zr|Y^4i?P^SGTTa'
    '&dTYG;@hzytON%D)`k34+lX?PL`a~V57ga(7$&9wT@av*6by8d8?OE|bFF?Jx2$$*^&E1S^XAA3DZM9;x46FEd;M#svXW)6M'
    'z8?OD%1^B+>P3{$@RpRv@av*UzYyze`To%t=O4_}GkA1tq`g22aa)btjGF~}YZ<I^0j^bi3$)V~)0nqk7WLSm4n2L$pb6w$;'
    'C+5wG{@I#^L(z}2Q&3dVJuOv)!=$Y2I_q=zlhlTDz{B}fNNLENGezCV`HAZulMsH+12Yef_gq(G<Cbh^HT53NIhfjj$aY=D8'
    '#jN_ZAn|;}<?woO*U$D_M%PsnlahD-%^4bd9LzDWM64Hy!=Dx@gMxllSI<-nrS=GlEU0^@w^zJxhnLp477};7*EqI#RCu{08'
    'u>6;(px@&F6zqA__4PGZ(eB`@69ln6r4qn@!~;Zl!^xQ*;x$!ZI^oxSO%o@KAzgs9gVSVh6DM(=_a(4Kdp5gE$rdDJsEr-)0'
    'hyh|f6O)F;*^&H#V{c#F?y`M>XG`2ZU<?+rhn90?1sb_9PcJg}Q?C}x#doAkNO9^q;*Xl?;TeX!ksh3cy;QjP-8ZId1)Gp42'
    '$<=eH7t@FAQt#6hC{7XfD6uy#>P>aKo+b63PlkG~t4Gv}ojr5;b|D<a0R#17X3jk7(O_EhOk{WV5~;VgzW(*sU$3vNR*ia=Y'
    'AdBuFLvI{gC5CI#fnLJc7Yb->%|OTIQ@FMxrIhF2zx1cy?E*&@wAz=2Uyixl*^^wer&DM-|9RdKP0U+&uE%@SLP=<NIhy`A?'
    ')R)-s;x@TO;bF1h~QidKBWCUbE*PY^fK6Jx<gk>}AU9#nf=uz7E-Xg{Ws+%qWw3apl?IP+OmZujKePg?gZ|XF!^`BI;2|qj)'
    'uA_3MbORc8#>Rz$f(>X}_V#zT|5)Vk6#Y9(7!53+VqchBikCh8IP?5Y{&;f${hwo25?RLj6Qw5&4ol+{b4o}pS1O6!r%9$_y'
    '%vA4Dg7F)=OiE*czdbWC^nWUsLDz2~y@=(WxypZVT#}65)7jfo-jVoB{r6-oKmmK1n<nzA%I?dUeZtB@@2`b0gGvLf5Qbo0l'
    '@MaC0N=B4=A?$?$Tv8Wp>O`)6O#@Zu=R>93H8b_rD?&Z{J-C3q{qe-NY>;tOx0z#T7awv_FMz#pfJ=$J#$s=w$T;r0nR;JWW'
    'FU>}W!}#x72_I88N5%_D<z|6rXJ+(+>IPOLOn|CHFalvMrCCy>aA9Tdg$xz>b<tvwxi`_9#3mnNo!<oQJ-E$>V3Mra*DZ;0G'
    'A}ED9X)2y|1fIJzVP8hy9MQ);4S<$GH1_VOj&m2U%v;s826D_1r)<8sJuSC{5{5=X<E#E;`Qbei&!fb@%48)HGIWL_KGbZGR'
    'B8UBm8-vYDp^<0-&Rd<UKvrQYQTo_r<@_f)f<p%=~NdNS=E=Pj&D+Exsju&nB(+|In+@}T-q&kHZ*?h7<$DbT*$@9kd=xi`o'
    'k;~Hbz*Z}uu3cFfayOR^CC!<{B9n}nR0XAyOh=0W}3vU)ySL9Y=Fz%e~-NRY%O#MKn78vVWDDm(7Z2hwwK~^TA=lq(gskADU'
    '(S^=p<`}o))r?k>_a^<nJ$Dc8Alg+|hN7N1tw*RUmwE`kOY`9hQ!lt;*j-bim(4NfuxK;2l1^<WX8IIw1+lu#{F{nBZ&F@yf'
    '40EuLjMMQ98*7r$(_g5OYO~fI#$kJU^LC5b7iW<2gLr*DZ9`5D){a1?~g@Bw8e>fsnq*W2K8dBlD#XENv-ILVP_W|3vDG<rw'
    'ArD(J{Tr3D0N#%}&lWAfNLyoe0-k{KT9!$2tyHKNF6$tEb2h4J@6`rk%6r4{=w`)LW~{He6oT$VFc085>uqM>%2PEm2SVdf{'
    'c8p06jE>+1={Gle^S!IdKi7b@?fZ|n0F(DcuYP_N})_nqbLbFUosI-QMgtf)61NbIdwI>3cLVgGiaN7PGq_0EZUhFXJ(deR4'
    'zK$LW1EQWeq?;=(np1!TmkE0%|A@y1Sy>B|5%;GDnDX!kMQ;(H1a*-Q)#?cHa;rc(9GP!!0saMI?74XS~3SNCHhIw1=*~AsY'
    'ntFN<ahQ6*FIYwl%_-c8YvpbCe7F^$o)GTOj#5u;GG-N}o&f4?+9dWu9eZmj;saAoy|Kr*sr$U6*rl{y-e$cV)T^Yk2fKu2a'
    '2i}Oto9Cbr=5g3w_ExY=3HPwLY>HU>ss4cN$l(`c7CS%CEm}Lx7C_s^<(9OnR{~8UR|3=J&W<Q@H+7IWL42=r(U)g7fKs1Uc'
    'AUq%}pm*^!HPMn{OB`AN4+sXb`5kpQ%7S2yqwUwFef!<_$V~Yl%|IQ%^l+@9ZJ*v{?qm7H(Vg_Y?K<CiQYrFK)*MSwpC|5mV'
    '2YUs&uYTQF!UudXMo&6s-XwQMtc`!534F9&*t-%n}1yh*)$)WgvYda9dCy>HCE9w2XXV?$E0vuIM1cerP`Z++@tP~0xW?Y{`'
    'wpd9E$d_79*xl^7OnW2}9dPcE%vgY`DCh9@|@;8occH;JDL}ZpL(5{yu#NB@pv3?oQi~f2FaOLzn7Z>MeA0|UR+$}`dYcBOn'
    'Mcf7KYH_R+w<|4XgIWdN!onuRePOWuLOm;St|n0rDuNg1d61W%dew?@140&hd=@V_xBX0MW!6{Wysp&SG^X`@t{xUVGEr~60'
    'w19^%_{>F^#)~7kJ5UE$oBk0Udu~8tmRhb2?{jFX%!WwI``~8=iBkO;(lM;S-j1vPQ6Z=s|Tm7rUbR%;H`eOrsCkWD!h_xLf'
    'jWGvO9ZL)T6XsSU64?n0J10@$utFn~*n+dRL>-=g*%<SC<tQox)iN?z(vrJ52To%ZUp|h{X{>VV($!7Eh6*7OdrHwn(0NQ?x'
    'z-7X1KEcE$fNeW#qwtzU$@;CJ=ll(j&o-l}Ou?i$=zky?gbh}$<)Z;)g2ZCbltg9BXLgLYwH9uiMmYWrR?^^kblqQc6RiE&Z'
    'jM5zz>R8;ho2FLq^8p3V6iYo3X1rUz6TUs{7Rb_Fmxk4&Fy%zkjT6V?%vz<Gc`+F++itEJHa1*Gvx{B?2tKjv0wYs*d-9LF#'
    'QE#;xeoK0YJ1|r4MarXCjsUm0)Qbsh&prn1JU{g=KL_lps-jbBBvuQpFg0U_4w<H&5>!Fm6m_;6ox+8}mzGWOrfc=Mn*P~L-'
    'FDA&B3vFgS>IXd2v<|jkl0(;Os3x2*Xv)e$$8vW`F+jv^(sQW^p?Fi>g^YG_QZgOa9u~w=*OLZ4B16q>Ro*f*{Gt<o|?Kv-0'
    '2G~0pN_=Y8ffv`Fe^>07e)+)AO{RdVxIMaoH5a^uzUe9`%^-WPN81sAo#-Ep8@9xIjIb-$U48=iX}dsF&*Oy~stqbb>|InVX'
    'u{i>qLqeT>+7KI&b5j@VT-l?XCX&(X}&LIPX_rTAReP^ST{sK=B>OI@gENbJoAiWw1K?`xpms@7gvm&bg0z16BjYiYx{IjNT'
    'xts3em%?xl^Y}NLo!On6~@3X-!E9vZM>Y-LjTL+x3`U-avbs&<WsfTAVt<@ssKYb#hnt@!&t|(PLSOFCD38n0cM?LOnv}o!H'
    'UUBN_#NPbk!o0bJ8>F86lGJmf-8FwTW34jz;lWs_m*%(`#zGnx;PML*Tco%!QSTxT^+qP@jVifBgZZ>mn7$@8QS@=-7Z+MbN'
    '@7X>yEy8u2v0UeX||}-{Q@lbBSPolb?;}lwE&BAXSFBNRAO&lkKBHtW^ca<Qg0ng7m9l8>ymVmdTVeUJU-Z=Rzd2ejiu$QW~'
    '8ooG~^Q-NWG+nl#d@XI(xCy`}{fG*@F<bE>AyatSwq(R@9S;y+s(i-Gq@_sVX0#UZ=C(krNv0U{JYT#p|nZ6>g|QFtoO|F4K'
    'CIc@3qgi{|QFNsm`aTQ5aH@7zqii|o|9GE;99>E^3RhN0bV(`>OV^)Ruwpg@Oi9!iY{iWzvyri7uzh{k$_UO~y!+c#6MUyyp'
    '7wDpo#pk0`$_c1&5MrP`LHV6?A44OtgNbJpbR3;C+x-jtklWFVeGq_cH{p1R9e=ePR%?of7mjT65F9DPpsdrh6Rgq)`sn>B~'
    'w;8Ns1Z{J@7Rm#*)Z5SH>ZMYTy7iJ5KYlEYdY^5n_leY3nqv;(Hk6W{y8cZ9^-@CIwY9Z%Rv+q_GJAvaR|Pe(TQ4cXCF+q)f'
    '_k==Oue;r!KzgbOVt(~<bYnP>lU5>ZeUuEk*`Nq73%r=_6%i=>Xnbu6_xwhp_fX%aERN;ZoLm>Rx>^ntY%bnLoQi?Cgp6@Td'
    'hIuHiO*M{vhMpjO@c14Wyn(8ZgV=x$>b<=SpQa<dRK<dQik&k8$_bs+gRz(vf$#H?Z9%nWjGw`mL1KOP|6`o5YQw-lds(SH_'
    ')b!~>#UTw<?dY}#9^=vbcZu17HY{kenG9pIGKOO#N#$Qs~&$TX4m*?cOmuS|8u(-~3ErlPT0)sAqH0cPdx01vXZiD|uLy}Yx'
    'mu3jwlE^S@CO2xQR^oa+L2&Ix2o!xCY;w!HBdpo7Gs?8hGu9uB^>-EU#WmyoJ#Vqvoh<Yh1q37AMdhygVW%fp~d%-KPM9yKH'
    '5FzRT*$mW^M}pK7?UYg7y8C)%QE#oXIgx1ZTt6n3?eAMMk7s0U6VrMuO%whi8}#C-7maa8@k;Yk|JkiyTv2SbmB_njIg%<2l'
    '%r691r(&D^s@J|)N-Th1k`O&x-7yurZ#Rcc?7@Lj)A$T7oAF5t?tBgn0kGalGNY@j%nC<h5domQxQ--Xr#8DNZW^Yo(Xyh)C'
    '+riqoh5NtRmEFhg>~8q9o;==vQvGkow0$%OJCsD?x=JtlF`m*K4$WD>XQGAC4!B3NOeglX`2liEpFjj2DCb{l2PS=x<QR7`%'
    'XQFZ%ip>GbWZ0!Pp<+#lHDpS!=-{xMA|XJBsc!hUT=BJ}`fsX4t$#JIRgPK^Ob7KI{QKpxW@GyqvrC)A5@g_o>z=*ZN1ApB}'
    '+&gloK%^Y0r-jEOAM7@oOueVy|5G_>B(2m}|a`~Vs8EA+8-(dg6Knf2GWY=CFZuJLvsGoy*GR-Wx2ajoJcdSTXe(P}0W>0SN'
    'W=My7satcWI>uElo5m3jx?pl2kP<@X@|NPAm)GM?RE&>vl7LLzkf}b=ZaX2eT#&}J*l4?5H|k{_&CsGOYZcZTNGWIZ)%*p-w'
    '17EHJssf=eny{9-Rz@J2;kfIhBfvx@{5apbD0PKdaIS+XJA%qz*Bj436{PSe5xljw6EvXDZ<oaI+{(U9&fuLu%CLM4$pa%db'
    'kly5cO2YUa)m#y~-h4II*`6E?ggR_j8zf=;7_F0X4YTSLr^Fdf5Y2-dN`0#tb`}*;*>~>}=Wvrv!KU@1nk*D$aTluBILfQcq'
    'y{SLo7*Lp^n;pL#+D!TQG%^}yK+#kgygu0e+9Bz|_BJWaiRn0kH8=S8WvPp$o>ruB$=3Dh(7>tW1_s1lwl=hSxn)Kjq3&Y(j'
    '*wNG65sK@+u5Kc|X5e<U1YCkE#at4f@4J7BBix=`@(AU%hB=-9Q1NG7eGRRuKr5T1`R(*XqD}j2Kb^-0Ds!6ZtE)r}+VbMlD'
    'E)S~v7}stg+`up0gr^U~5qZt|YN-wtb+6O8f)`vjvJmy^MZI7-14|Trd5IVM@Exd#7yEE~UtWKqufaLMx_;vqd6y))a`6$r&'
    'Y)!_h`o;&*{OGFXi-UOSs}qG8pCZC^~##gpb)p1`T)`nTU3yKXEN&t-_Kw;?ZWc{fr;|lSt|8L($~AZk`5nU$V2D^N>5M~H!'
    'ewLkErJqE57~qTUeLY6zW;Yu9P4zMV9RBoqaq9!d;+mcP`tK<uI-s(l|d;eaiBHSzpvZJ=LE)QqrQbcjf9*DT<ChkMO|A(7i'
    '|0Ys}URUkCEHt|e4Dg8Bn>rJj~q>Gzd0*zXhd#_8+<^3E^7;gj$~&kvoyGZo>2{|Cp>6-0j!?m4%JaIZc|@LgUiwjuxE7G92'
    'kfAU*2>Luzmj(Qv425i$#bfx0dixrzv!pVI{RxeFPnbLX%ojq{$0C>PUrMTicc-qPPc%f2!(hEGdig2$K{Ltf*w9_-Wa3SY&'
    'O}RdzUel<z`EAHLR!UP<ryd`~?nje~qI&d9ji})`+P+bUfT&l{*}M2C-8rP*h3ZZ|!|H}2pFEI(dX9T{h1V|eyP}@V=Os~(J'
    'odVq*i7*B;=H}i`s!D;q8>9ld)T$IFK0F6=-IyPSVj`|jq5Y0n346xcNWzfI79Ry|IW{WbLZ!(!f|mX51ePA-sjP11Ww)+#<'
    '8O-Nj-4*u3#qZYLrAhQdDj=Ygf>>2HP-9;f6Iu*Q@U2n5($DR~dMR0Ni&vmiMudxgU{bp|oCMiM=x@Wqd%mp^pdG@w>bMUg7'
    'x#ewST-@a^m(je5X5I06?}5ZjJMNH@3vG4BXxajy_|_$}JoT$OF$%<52H#XQcMQo`++s27QG4f64orydi1Q-BLCdM{KfGJgF'
    'm=Wtyysy<O~%)+9#GMiD2#2(Z7P|1gU(;Pu{WR@x`+7?X-aKHW5!r9x5%1o_R{~0pHxN1YtzJYq$>7%sXn1w}ehkDb!AyN-q'
    'phR9oK^~@STPCsj2=!2apt)kofdF^YOubHu%2X|=XTlzes_bjhIn={?F2ucRS}mN`BkC2a;##PyVDoZ}YJs167Q<-Rw|sS3J'
    'zvk$tKb2D%u`?iSr(;=%p@a~m@-h$Cv^c6w{30^Q`SRmFp1_4smbrPdTCn(xM0bZj2aX(%yry-*{?Df$gwm0lCx)6*Ko$vD8'
    'MaOV(%il1nuHuWPIZ+Mqt!Wy-{=t+URpwU)gEns|WSKrPFh^S~i($0Rnkb%S&;WkdCaVC#H;2ERGVh@HCn6XNY#2)wORWj(Q'
    'u(@olw*lzlI!e!+1xa`g&2durmsnLb0e4jWg_l*As?bI;V!nsa9Y_2m4;Cujalj-z4Aik?Edx>C){pL`>0)u5iIrL54^3Pr7'
    'mHT2@RmQL32(uj1EbxJ-jD5lI5`A}L49_MH>>jDX{Q<{%kr1b*SGsU+R*O^Ld+OuAZM$l^&YuST&3v}bqy@TEqIfo_()1Y||'
    '`;(=Ly!Q3Z4SO_v)Ppt^bmMeqikw7~qiN8({CV_AH7;vk?<yivFwHewPfIxhJ*kn>)@q=hCcN<F_1qv>XwAH!z@GN$<Vnm?C'
    'v|>lgQ>S+if?P;>J@YL2ztfKxECL_>WZWuQteC$5n$W08d!6vr@g*7>W$R!g{GctT9G%PiBD+{$mV59J?-^XgnFKqGBXC9!i'
    'st-u#L)!qL^}&dT<A8w6AAqTB%1Zqo}htpw8Cf+M==-`ON3*T{zS`cNRtZeZ6pc&qqD*>PDY0eZJnvq286VDAMoi1=D*|-mm'
    'AXiaL?5dj}#>Z~5UmK-Gyl7Nj0m<=%FHdRk7j<xx*ZxWds@ZdP6|IjL8VT1GKvkESw8px(J&g(h_d(9t`W?9<d!Ga3%{q}LZ'
    'qy(_&64L~Q=1#lq4qn^|saH;2vtW~9PC7`7os%FUIgImpTPZ4e34z!lL5*!y|M8uTaKI*B^R@Xs9U2C{$oh!zqUJY85i#vNH'
    'qFh2^4+|G(5^NWk$GbRJ)RTGyGU<2jqu$5!i+JkESz8G<Ig^3oXh^-$m8Kph`CRJBk+lj@&lN<L%YA}rJteQ~$SiveD7Xbk_'
    'p$g|{=#C)j&?G41(%)96<(|My&&~A%+%ZT;#-riw_2l5ft=1>pIp5%sD~6g$EX(drr;VzxM!%sqQ=nRD9)&zoymc;i}Q=vyq'
    '>(K2GOqM^chCDIGc7U@4=%ZxP5u)jjUCNdSoRlu5?lY+)YznZ>>%d|A2Z{Ze3CNwr4YldUdDX#y6?X-e%eiZk=8vxtu+UZ>M'
    '4wm#9b9%Ci=7GgW*5g50&bruA|<dlcW+i+ZFg+G^O+j82;3%0@W3w^pzBe0FD#;@c@%i%Zlav-9<$D#@u*${WE&LF@I32eLb'
    'RG=5v=C@yUQC!2JHE1kL2wHbcwt<~){lGWKG=#{@0_g1M#X}tzg&*NTaGkz`Py4$u=w{Re%v$s$0k=CtLaZy|z&3iOak1Xe2'
    'NGFQj*ht<1zFy1tww16ijfOI&r=D?kE|o{nxEmptM7@fn_58w7!PyM5oYYG-jlH!RzUi}2kDzx8)I;R?Mg<s$DUS2fs5kX#J'
    'w0C`M`^><6M|llW2BxQ$z5lSrXE3WqSQl~y|eQR!6OPw9LRT84)vx!z}2XW4#qknENa4x;TIQvg=D3r%xb2LoY@%P+{ggBjc'
    '~tm9bG*(Am~jc_0BF(2}#5Zgu+|8Vbp7fTs^6!j4CWjNq}kX0O6A$Xe$MRdMP94$PM^(q&B`ycKky3V<ESOS-lLd9yRJskb2'
    '0xl%F%Ytbc&(X(>wy&}d#y_^F3yDisw+M6@mMsg+t@cItIDHlZbNV-wxD&2QoR#)k6fbU8!ag6o^|!o6E(_Uahmiha@%ojU4'
    'SFs~%)P5B?y(^8g_dF{}SG^xVkQIBcqccqZ0+(0F**KF#6lxXK0)tM*tLp!Q787?~D1a{;d8{guk^z}Mk<1(l!uh#Lov+Z0V'
    '=uM7#Hp~MKjOt&&^|X`&ThRh}y;SOjC90Z6y>B-=GH%^Kj}NbHAo0-cgNqG)fp^M_O?|iP>ecbNV^$&VK8Yt!ZaCx2^10^z#'
    '9l7P@2UcSRjn$@4Zfa}*OME76z6;quA{Duj$)(pdah@ueK~a%aJK>Eb1v`>ebMm*<vZ(Z^?c)}hq!<|a`a03lo6@385g#nu0'
    'HIIM4sBlh*ySsas7I_is4W%rkcSU9^qm_Z{r(Hy$#37GgD9Bt(?8}n!fXSpO806@qyI%_T2u{m1__0a>V(lrX9+<h|MD9Y*$'
    '^GLkz4sSA4s@fq}Yn1uhyre)6rR-sYyHUZ(?Ja1{WDsk{w!>l;7y<lQ>Nt?7F|LcRSy*r4Cv-<Qk3X<%vWk}J@aca9p$>gq*'
    '?7n-=#&}-%CW2v+7fN0ZawHBJ%)U9_Ql8lYV9iSUrN2G0{qX)%}4t@tGu(N>|`fka}y1qh!4SW0jf#7QNNv<WR)dGPjrQQWD'
    'D8yN_3n4hq^n}Y8_Y!=XT&`Z7M{tRHsgoI-=<X%=EO%=ABnq#dA(2Nfl*!gIE($#3l6sh(%a_(;g-fhcT>YijS_<_#fi1XBh'
    'aNbC?!nC(2LoKIP4x+R6RBqSHCN8hi$D)tyh|0Q=4sw59N=D!DCOI#q|Q{rL>jC>$6$8@BVb<dNxcCk@#rNyp%0mJe>ZZmC!'
    'NC@NNnoBEx4DH4siL^6*V+fPCq_PXNAkrWzp%>o(C)}XhAksVbL?CEKtI8j$ORaunb!v#c1LIE^OVU@L<X_Dx2SA$DY$6Nk&'
    '%ghm0so3j}@$?zk0MXEjQw;0j#6OYe@UcJ($g%S+K8l&li3Z5&b<jV4~fWlmagBLB#Qe?AY2@sYV<Mdur$9$AfF;LvK6p{P*'
    '`tuUWB8D~$AT!fFw|A@9LB}LlGtwOa7UC*HBjjU3YlB>x!>p?Pc%oPpozCkBrc(9CV+6nJC`Fh1_89K8^PaIjLUgo0-&t-@!'
    '9EWR-T~)Nzipb=_Z9KwJRz)i*>j^b{3>P#?nNvKzL(U#qrOY<QEsJ`P+Pj2O%J``Vnp5qtm@-o;Q?7=xR-FPGf((mjxP~&8V'
    'RHny;Oo(+1zE*D-A5Ci!F9(&#;c{=isbc})RAH>=Nszq0ri;2x@K!A=PG4LSC7&JWc3Vj%bUSP?{ZwZJx@y+i#0)raX73+L>'
    '=@Y^&Hd*Q~iUodN$PzdKZyZ%<Ss8CAQh2vv)a?3J9gUe92nMdLgcndT_xwQIFzVvWCRCN!Yu*lKs&oj#MaZ)63BaGJIles-i'
    '3$urjp~!;uqpsV5^`rd8wx^{r$s;1cx6DmnQ9!?~9}&RzLjyz&($e2~2w8})cZOPQ;<H;~+Gxz!EE+Z5rpL`LduY*O8utish'
    'h+?Ol$2(AQog5JxqXr%b4H;$r)qBP@S|5OPP!ar19Q#ZMzo{XI<yz%0Yc8x2zAaWCpX7S0YKc)txP-0M!90TX?Y8)?W<`+F6'
    'N1=k$+mK7-q?9l{V`TL}pF6cN9x*&mxgPrVsQOny!4;ajC95$2TVrjM0Udi%ovLCDm#9ZZmNme=tpDnvTBr4>XiG+xGqFeEZ'
    'L6A%D?~jqvdlrV)Oooa(VM55P0B<)vU)1-xf!=ID|Kw7NH^9=T(U7yZ)0<V<n+jDJgjkbH5y@m!U(U4R(WbGg2UpBtLcbuNn'
    '0;VS`YeFU?UK<=#kZ0hUL<k*BG_RQq}|5;o=Ng${4f5z@4GnR#Z#5MLNnkiWwN#QimQ{Z7nFUTv7s#xdR`g%d0VZ49bP$a^|'
    '*e)KVs2ua%>iA*n}C5?QOZ>Qk4cQ;#|A$q?d>bs4w^)Uc|k)>3xXnsP0mOz^WRW^4-HAtgPshDeQ;Lp{fT9D72~qgXV+mD*E'
    'Me5I}KmIBK3R(7bj(di_XGe}C0tknoz`Euk$9gdDUq36?5jwmBLTFO#<g}G2<l;3mHdYxnm`Hc=ykF35XJnD%uHT=e1#qen<'
    'Yb~j$mNKUI&>=+HaYN0c+0;v99(l!NO~~wBmb3=<a(vQKF<QzjESBeLDTB5QmNlfJD4a~xQ`UjLl!P+wCNYn!5$iNSV6TMNI'
    '`sctewx@6n)4qlqT6tlma>vr=8k$iC+fK(i!7dc)SOJ#1nga1mC|4Wt<IO_uN+FJUKnPsmNMec_4V3<B3z%ySbSQK%C}_A5E'
    '(5&35xla5nYXS4{lIPxfRhx_G>8%rKXJkc^r?B$q2V2I<ymrjI4NY>+Q(kq`o`l?Rpy<@zkSdh>R@b`n5}P7OFgtMpB|=WSM'
    'tPlEzA9sfVk9NM4GJtYx)d+_zSjBBWMDr*JnZH9<z!%DN(hT)hfU;ZhxgjI5P?8ydNK6@cCbW%S6%N)&FnBv-GpDpN!~GP0I'
    '^S`Yf1ou-v4ZMJM+17Bw|Vf>b`M@E)mC>F)&uSU0!8DcndAq@J;7H{DO4r_qU;AVpA0A=>b$g<3K@(H_6>eqp;01qLKw=LE5'
    '8ab?yq$#>da-w8pQyo}ypLTN4h2t%)HNcgqf_H)53{K$5D@_zxW}U<)Wg5*OBdZ|ww4xO14hR$-zzZRy-ky|Vk-B>_DsH04a'
    'x(O&q(MeD&8b9JOPK|B133&tsVQ}b6yVd+qgrj0DdIIxWI1JL2KDTbkxj3o=V>X2py%l5!BNdWo#$ifK|)c`Az#Bpmc`~bB%'
    '(}4R%Kt$06l$x`KgDC&N<#>JVd>Qi7Y3&dL*JuMplWu9_odLrbh)H5l$$}w8T7@qRS#gy@rV_Cl+w2kU>UP73zf>_S7MC_=L'
    'KYMUA!&X2ZT-vqY8?R-=*H3K`k7o6=C0eS+b}JMMI&z`h`^FR)Vu1(lhUS#CLB4HH>T7)T>mkBp40Su#`P>XDI=HAhl(Q*eS'
    'F85vn~s7H<-85votNez3{n@mPVR%2(cld*g&_l9zkV<96Wt5b-($r30D8-zNW8?;7<jEt;CBWW8vR=v<I`ch{L85votK6^9b'
    'q*fpv1}|>|cScf(OGZXkqr_eu_Q2PJ8D{ADrp6XBGO|{!8kJ);l!<m^WMs9}6{T7Q85vn^jhPA>l(r)yBdas^IwU?oMn={s6'
    'NcO#^&yjyk+tev$lWxog(N9uGBUCnuP-)pk6Kj7$jF++y$$F_?ofh{jEt<t+}j8+Pwq)0XOE1Gtj63E0@MXI^jb)~PRTtoGP'
    '2t5*u;^uO}Pq}g|^L+k&%(rmwogckdcv*k&%&+k&%&+k&%&+k&%&+k&%&+k&%&+k&%&+k&%&+k&%&+k&%&+k&%&+k&%&A-2O'
    'k|Om}z'
)
