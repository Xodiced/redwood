# SPDX-License-Identifier: BSD-2-Clause
"""The empty boards for ?battleship. battleship.py draws the ships and shots.

Don't edit the data by hand.
"""

WIDTH, HEIGHT = 1028, 542
CELL = 44  # pixels from one square to the next
CORNERS = [(44, 78), (564, 78)]  # the top left of each player's waters
WATER = (104, 160, 196)

# The color table, then one byte per pixel, compressed
PALETTE = (
    "fffffffefffffcfbfdf1f1f8efe8f0dfe8f9e8e4efd6e4eedde2ecd3e1edd1dfe9cfdceae6d7e1cbd9e8f6cecef2bebe"
    "c6d4e1c0d0e2bbcce6b9c8d4b2c3d5abbcd1afb8ce86b8d6c4b1b9a0b0be95abcd91a4bb99a0b468a0c4b498a18495a4"
    "7393cc768797e37172e06364c85d61687a8b6375866374865e89e04f78c85a6c7e3c6bc65164763a61a74255683a4d61"
    "2962d62556b4d93c3dd630319e2f36482d3e3144592b3f5327394e2045861c3a6720344a1c30471a2e44242c41182c42"
)
PIXELS = (
    'c-rmV4O3dlqJ?4NM|G*A7)`LK;ufMM5<-Dv&Y&~M`2YXa?frpb^h`Quh=%mDswSW|J-XJ~@9y1z-ro}u5fKp)5fKp)5fKp)5'
    'fKp)5fKp)5fKp)5mB!C`#=BrLhGXc{PClDF#GfOD_Rr%{`+4mj2-~ijRJrF5Cr_`z*;j5+(7^ctWwqh*+KvU))4|$0aQR>HG'
    '2ULsCCrJ_XK7RsCCqzmH`$5mH`$57?7v_wi`fEtJo26G`Sck<Y-z?{e=M!y1xFo=fi+k)aRdkJ`70I`BtHW=6Uf!bF0!>efO'
    'Ywc3ll>76)u|qtVznXf7Ulu(efuc589dtfy;MpRCn<HtW_wHS5>&VZa+{yVTKXasOz0d+_kt;%0Aq`&0SpQYXdT`0>^0cB9e'
    'QJgUdW4~s8deSEkXRC5)#i^mop4HoyVuByACp5m+dFyJ*A(5SRgK;WSM;Oz14)_FOoJg)1Ji-$HFjrhg0#^R<~eXg-_{V;2z'
    '`0NX_9(;LWJ`8vxEuuOq4*5o7@bK9Z1?4C9>LCRKijPkoKQ1+>9=-i=Q=HTz;u{}}2RvvnSk$e2NOiaP|9w3l2D~l<wwle&>'
    'adK5=s`2;tiF3t!=YqAJjxHw&dv^&8E{q|^=FF@zWi1l?ALLU_~6ZQuBWq>U#O|^bUqAtI|iJb#3S|H=YL|r&Qa8$X25pi-N'
    ')0Dqs@n7cB8Rb9reY{yT<laeUQgHC-HHc)#E=6ij#ez^2?j$7xu4Sm=6P9l>rCk@winn;B2wbFYlgjm8bWT0o7?gp1&6ltxo'
    '+1jjigYabC?<EeIAfzclN?f*Mcf!+^JA!1BTVUl_1hrk4z;j@+ed_?<@MQ#`CUH_DrGH4v#177trIK7MKEap|yA{=0qk!h9I'
    ';+6*{<SO+{kTFXWK^#cQ%Pmb5?M&q|HUp5+N)y-zTG&m?O2L6!&4-1IqwdVzX8U}2BV;%4n12&&tx*rt-P8vts<xRP!-)L+P'
    '%8P*{25kPMTLGCc;QG2*oxI~AT5j51KOVSS_1U_*@ZYF64=cs5U7yDzzPu?9_}}73^;N+W1}x8deZE;z;`w|S@Ma7MJDcCy5'
    '7;cW@IEcJ5z8ICrIq_>akL*b;w8n$iU(Ka@xM_X;ZGQ_QOxtPX29p8iWkr3!+_V{6D&{3i!Hk)1}vS#n~P1p<xRn}c%W|;H`'
    'O&m{OG(Mvdn;`S<8*avlr*XfH&O}EYHN>*b`hZV6gf4kW!x-jlDQ_a2jtmi!Hy31V{CBOAJ_SKQ7&UVLl9abp~uK4)}8S?&&'
    '(<>|q0-crtJK<9NRrkKtx<^SH?0sxAhW8L%{K`Lw|Gi}PW?TkZ*NG~NxqxhME=z5e-R`(3r=S1TU)pW?AUC~g{Iu}gSTUkof'
    'UpxhHYd0@ci>C5wBz^gtlaCWv)t@xks2V6HEt_7;$2TLdJ;*5U~hn*ES#cBSxV%xvD^{|!j;(ox{lPL~<>V-f~`vE8ADfy8B'
    '?<xjtmM8zE{eZ{U^qg!wE)1^rBS?xvc(ZY`IL&XzgS|eiU)~Sc9-LI<d0{>bc;!98=6~B0Y*tSgJnrA0FCDYj8^u0wv1Pbb4'
    'm)3ZQNTa!30_ykc|IQoyd?upzhb~<b+1Cf*9`c)IPM=l8;|_WVuJm6(>PszRlwk%_5@F=X9S+lhXJq5fcmg3PRj8q`?H6;2T'
    'M!!v*P7_i`~PAL%KNji$~Yb9F&`X8|B5oG6R-ot)CHiaXt)qD+YYN`n0oPz{#LcaS+F)e|;i<{B#Y7kAvzW{^8=FT-u-3ulD'
    '&=Tndz%f1B0Cz!C$t>v<{$eBLO(@_arFcx49EhvmWJY5ZXMl>Yd<K;y}^L9_Ajd_r+-|5ksk+7@`WC)ivt;JVx(d|^Hec+=M'
    'jzFXS-JGvUYtM8s(Eq{9PlAy*$5#HY8%Ah{w7cAIZtSZXA!tEFK1glpO>{MHaM=#BX0k6$~^YSIW&lzy=xM6p;wX}Qqh=ux!'
    'As)%+i|dA^Ckb9;Kt-Gv=EH!uWWe^|>A`+l5_;q0>IDYuSAf`Fx_sX*UjbaQV81-HPp_W8zTi0nif0Qyzce2Pyq2!d&&%_0y'
    'tyv^sr043`}8$D=f#Tt`l|<DKTNWi>gx}m&iXk1`Ft4gCMp-_gHKEM>yJ)PPEJ2R|8#lUADo<=48ESFzWr4GTR&+y7<?{2d^'
    '*w9!;tDr&*#Gc!T`bm!T`bm`r>zq(Hm>#_X%bze_epCR`feX|8O{c@q2~u@BeZ<UFG__#VrI}3Rnna{)dMC1_3*QQFkDa=Z+'
    'u<KmZ7=?J8h}e|h*16!2$<i@!C50_#M8KkrtW{@;Jln&?LXpjr$3MQftjJrNNR5fKp)5fKp)5fKp)5fRb<s@bUDAEgbw9rn8'
    '2VcJWUru}ZW+rLfyE^hn%e$vF_eyMTdv=`m(#Ux?iO}|#scRY>L_9p4y!f5`jQS<4r-=Ee$Vx0U&5A@)*dT_B5Lim_8bY2V%'
    ';dq)dxLuCjPt54P69?a<4vgw0%{tmIzu}Zhg<2_zj&_TYI~Pe^JuJqyzwu)4yK+=@2zI~AI6csVf2&?N+)2$o?035Ho9rZI-'
    '|7})+iBlLX?<e$J9|+{*-v)Eez({Dkn#-_lkTN`6Z7|Br`OvLy9p<(yZ2$g*ZpQ!@50Vuo&7MDwX+`%Z(o-IdXR4qCe!=F)a'
    '-llhn++=B`tl5g;fZLX)}KaACj~0B>!yfuv_3f`TZ6*J4s!gm6h%$ohwFV>>tAZKc4{R<Jm=>eJkwU-d~1r@wyDqgRFayn*C'
    'z*e(KQKPH3eqL_?>WoPB#Vnx_5lcSGlHdh<Q!!jN)BJU=Xctau{2P5H^fuw1x~6Gj&Q^V_mmH_2yCJ<x;K&VHKuT}>}~AH!b'
    'K<;>0g;cfT3t^?b*X$#9%Tv@deH*Jcw-TQgUz<yi@cXpDlMK4N_x5@@2Wj`+0*z>fjS3S^!*Ux^|3cG3B6r*y>W}cR3|2{qY'
    '!}lSrf5mrDTwc9TTm+6%x0vSTc1=5F+PGvs9>rL{y`-zNkKaT$-s~o>p7lTvUOD?&3dw5vcG~;Z&+%=~Tl3`Xi}l|)PCQM@a'
    '%WOZe3^RLxO0=ZdA-|>dqJ&~-|W(@_n9xhi~lkE_dhcO^xzlkL3;MLt*~>MKJo2g(zQ}Iw7cEo_%ruYC+;R)utgg`l>c_`6I'
    'Zus+f0*k#*4&@#(w)lC*}LC=bM!0wz%EY`iU8!2ftbmlCv+OAAZlw?W8@^1tL=xcJq0CF*r)viu#`H(+X9cS1uO+-lv{0W{K'
    'I~?G;ymlhkio5A@()>t-BRRLA4-ZPGJ0p)-t1So=(R)BAaR4MozPX*;UewCSbPZ*(^w?WL{O;&VbbshhmT%QKGWsZV0J%SCI'
    '-aWJ~QpI?6a%rY6r`7Xwjs@L;QY7g~55B{|-YW5D3o)4{bo8-@K@hYm$cP#5t;*3w3>=ZBI=%&6lB=+?~Ql!IVp3mcY^*H`_'
    'I7{l^`(iulTR+=g<!nU%G~V4U+x4o_gM54NgR-9<m#=i}-mN(MyH4@4&;4H7yrXjKIBkO`Zgi)<Bx_o}05<KprfTc>n>$yJ+'
    '24-~>pHjhzXSvHV9k24Qr(WnlOMsb`E)!<Zq$4-zWG5v+|BBT{@`y~5A=YDh=_=Yh=_=Yh=?*$p!Jm=&<c9MKn&1>+!=5}>!'
    '}qpfT6keAZGu6=`!{w8oO!+@HNvO$Q}dq00Vf50eXM|yu<*$VgTPUfUg+9cMOmL2JjsNWPkyD#{d~%0N*h{1{lD143Gf^@Er'
    'qWfB}5R02yEa-!VW27+@?0$Y8yDFzok7vc~{D$hHSJ@iz_}&SjrF1N0!@9+ZDRY9#yI8K4LG_MjE^cb@!FM%ib{06oaI2XP7'
    '5X+2p4%05R1=s~_ch)clH(?7Z{`y3gd2l@7(74~M+Cx4+`_Bk>@53=n+TmrW5?~j)kfwIq#0eX;c58@KA)$JZHF9KzsAp`Uv'
    '-yXCUf0Upr`<xk|2if)@E&&hQQTt1aK-uTV06oaJ2XP5_QQUTy7J;(Qj{$m+Zx7-Ua9Z4smKK4s&yN9mpa<S7B6~g11KG=75'
    'A;Cx7@!AwAbSkZ0}S9L2Iv6>@Dc;~iUEAb0KQ@X-!VW27{GT7kO2np9Rp;50er^*8DIe4F+c_wz;_Ig0S53L17v^!e8&J8V1'
    'Th0AcJ3y0koc4H3KNq9^k)qfF8IO;3Wp=0S53A1Ne#oe8&L3VgTPUKn57VcMOmL2JjsNWPkyD#{d~%0N*h{1{lD143Gf^@Er'
    'qWfB}5R02yF_u^1o&3@{c0j9t?nO#4xnqg&bM%>X^fw+F*eYWG6+Su;QnvSz?x>o}%Am3`(6(1Uy#(7nI!gfNtS<_yq-tQpV'
    '^VI+GD(1T1F@S)q;4aYOtXU+gU$a_yP^z8-N6V!uT8PMu>53K<)Ko7Fs5153|mc9J|J;;{<xAAIF_86cCnKGa=8F%m>1N0#C'
    'Jwexj_5}4HX9n!INA`m;Ko7ikO!nS4s0Vr=dkoM64B#aO=m7@s5(D^(0er^*zG491F+c_wz;_Ig0S53L17v^!e8&J8U;y7SK'
    'n57VcMOmL2JjsNWPkyD#{d~%fUy`L0}L=01B}H0V==(kUx)#;o?0~nDAOL`zjc5fxEA0g2Iv6>@Dc;~iUEAb0KQ@X-!VW27{'
    'GT7kO2np9Rp;50er^*8DIe4F+c_wz;_Ig0S53L17v^!e8&J8V1Th0AOj3A76Xi3-yYmvcDudtT=tnWKo7F*!Np!E)RBGO4A6'
    'sYdvFnRKW={rZP{nd06oaI2e*;_7jgYJ?a4l82IxV)J&5>k+Y7<~J;=8Qoe(Z%j{$m+Zx7lbjAf4jdXO~(MzY5MJ;=8Q-4J@'
    'R#{fOZw+Ey6jL@vOGn0MJ4A6sodoVu^p*6ml^gJ(|H3Re@;~q>7%a@0FZAj*?5z>Q<dob<n7B3OIlzrZ>71o2CdoY`fr}l!p'
    'Z%_~PK=$4{tOt4^dkoM643Iqr=m7@s5(D%A19*u6e8m91V*p<<fbSR}0}S9h2FL&d_>KWGzyQ8ufDABz?-(Eh4B$Hk$N&TQj'
    'sY^j0KQ{@3^2f043NRE#sFGRt(pOpX%Fz<IzSIx3-A&H^Z)~Ri2;1Y0KQ`YUon917$5@-;5!D$00a1r0W!b<zGHw4Fo5qEAO'
    'j5GI|j%A1Ne>sGQa@7V}J}Wz*r2B0R|Y00miOr4~G5z<#2Q(`^*`j2l@8kIFxElWS=zy^dNf%guSusF+dM8Wx#AUZiR4sC;P'
    'k^pa&T<;QoFVZ$`4uoB?`}GXw5>A#`P*Jp=S0V+IUE=*S)e^dMgbT*@8;^dM^nbVKOL9s~3sTLz4GLzu`udj{x1rVO~a=<F^'
    'n0cD>l1N0#C*9f&|viBMxJ;;>-yYJh>xz~th&j3Bp1KE4updRRf>@h$OFhKSgpa&ShOAOEh4B#aO@D&62jsbkd0KQ{@3^0K2'
    '7$5@-;5!D$00a1r0W!b<zGHw4Fo5qEAOj5GI|j%A1Ne>sGQa?1F+c_wU@Qh0`ztYk)>Ery0A<<({I?F!1J?q)!~i|O0A6AMU'
    'on917{FHy;5!D$00a1r0W!b<zGHw4Fo5qEAOj5GI|j%A1Ne>sGQa@7V}J}WfbSR}0}L=017v^!#$tf6>)L~1ztm9nc{4x{^6'
    'kNKD0L|NycwVe7$AEL(1UClFuRMAefA8{gNzwqF9-wlAZrG+JDtvj?6YTp9^}0r(2>3U06oZe9T3%%y>);d*bk7s{Qy0{0NG'
    '=J9%RRWi$XKm=gt5<$a_yP+{)gbpdMg=>@h$Oymw6Y-Z!WR7{E&m&;tzMB?j;n1Ne>se8m91V}J}WfbSR}0}S9h2FL&d_>KW'
    'GzyQ8ufDABz?-(Eh4B$Hk$N&TQjsY^j0An#g1{h#01{jM0#$tf67+@?082f85fYwv1W&mZ{1N^rR&;!>3yu<)KzyMxi0ADeH'
    '?-;;W4B$Hk$N&TQjsY^j0KQ{@3^0K27$5@-;5!D$00a1r0W!b<zGHw4Fo5qEAOj3A76W8}0mfp0vFqA{VZYQ+_IWcv5AyB7a'
    'VT{t`@9*T2N)oG4A6sY88Ewxl703J(1VN_U@r&*^dM^nv^$;7h3vCufF9(%AJCD#{Qy14cO4Mblf89-9@r0%z5M_^zyR4}fF'
    '57~FEKz5Fo2gBz*h|5I|lI8`v&>$eS<Q<0KQ{@3^0K27$5@-;5!D$00a1r0W!b<zGHw4Fo5qEAOj5GI|j%A1B}H08DN017+@'
    '?07>fbMVt}z2U@Qh0ivh-BfUy{0ECv{h0mfp0u^3?NnlgaaQ>$hGW!eM$w+_$)*8;r606o9}USa@WF@WzFz*h|5I|j%A1Ne>'
    'sGQa@7V}J}WfbSR}0}S9h2FL&d_>KWGzyQ8ufDABz?-(Eh3@{c0WPkz2Vt}!0+k?ANuiL$t$Ubuh=s~tU7$1jH9oc8i06oaI'
    '2a~-J_S^0Ep(XpA8K4LG_MjEXKPyfHJ=y2X06oaI2a^yEXZC`!XMi5$+k?yH3qaXt%K$ydw+Fot;^J@gK58QSd>Nnz`S#!<g'
    'l^2f*btU|#thJde0wkqp?!aUJL<?jYX;~+zCF0z4Le2XUD;>N06oaK2Ql>b!<#AoXa3xv9^~7DSu50%ea;NfgN%DH>+ToHxB'
    '7Ro&-t~&dXRGu=9BSc=6T`l-#4fSdLVn*>wzA~9s~414`h!4dVm4E!~i|O0A6AMUon917{FHy;5!D$00a1r0W!b<zGHw4Fo5'
    'qEAOj5GI|j%A1Ne>sGQa@7V}J}WfbSR}0}L=017z^aF@V-nt7ZUY+5`Nz4$uSF0=&ckJ-`57VgO$;fbST<R}A1g2FL&d_>KW'
    'GzyQ8ufDABz?-(Eh4B$Hk$N&TQjsY^j0KQ{@3^0K27$5@-Fct%3fC0v0fU)b@gIT{nDsC_PL)mA{06oaJ2R9+Kird|ADEo{V'
    'pa&QrdkoM643Iqr=m7@E9s~3sI|dwfqJr#mXMi5$%Ya(4&zu2zkS_!F+flO5o&kDbKS1{O1M~m`WRC%QfB~|{06o9}USfbAU'
    ';r;MfUn*+$an7><SPd79Rp;50er^*8DIe4F+c_wz;_Ig0S53L17v^!e8&J8U;y7SKn57VcMOmL1{jM0GQa?1F~C?1Fct%h#Q'
    '<Y5z*r1076XjM0An%0SPU>01B_i?2GDwH)eN9adw~De0eawCfR`Ac2N=Lh4B#sU@ErsAiUEAb02yEa-!VW27{GT7kO2np9Rp'
    ';50er^*8DIe4F+c_wz;_Ig0S53L17v^!#$tdBFu+(0Fm`==Fzxrpvc~{D$hQZ>5W2F*06o9}*<*knV1Vo~Ko2lL_86cC7{E&'
    'm&;tzMB?j;n1Ne>se8m91V}J}WfbSR}0}S9h2FL&d_>KWGzyQ8ufDF8Ekni3%C<6@OI|j%A1Ne>sGQa?1F+c_wU@Qh0ivh-B'
    'fUy{0ECv{h0mfp0u^3=11{jM0#$tf67+@?07>fbMVt}z2U@Qh0ivh-BfUy{0ECv{h0mfp0u|GWnXg#%R22iFwz<=uiJ#a0+O'
    'AOEh4B#aO@D&62jsbkd0KQ{@3^0K27$5@-;5!D$00a1r0W!b<zGHw4Fo5qEAOj5GI|j%A1Ne>sGQa?1F+c_wU@Qh0yS_b`_W'
    'NVmV}Ksy+k;^UUD;!R9$<j%F+dM6K=v4*2N)oG4A27%;3Wp=0S53A1Ne#oe8&L3VgTPUKn57VcMOmL2JjsNWPkyD#{e1pdOf'
    '%Zp(lF`(1ToiFrOZWFqD1n4A6sod(aIb9L{8)I|K9}YX%&Ty>A=?^dQ?Fj4#J?zdHg0^gs_}FMB=E1KDGM9_WGWF+dM6fR`A'
    'c2N=Lh4B#sU@ErsAiUEAb02yEa-!VW27{GT7kO2np9Rp;50er^*8DIe4F+c{tI0I-swQ2@XracI>zFH{*DAyh^5Cil;4~U3}'
    'h=_=Yh=_=Yh=_=Yh=_=Yh=_=Yh=_=Yh=_=Yh=_=Yh=_=Yh=}N|_5ZTEg6#'
)
