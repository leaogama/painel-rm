/* ============================================================================
   ⛔ ARQUIVO HISTÓRICO — NÃO RODAR. Use criar_cenario_12_2026_91xx.sql
   ============================================================================
   Este é o PRIMEIRO rascunho do cenário, de antes de a Cátia definir o desenho.
   Ele usa um evento único por verba (0082/0083/0155) para o mês inteiro e grava
   os valores já calculados. Rodá-lo SUBSTITUI o cenário atual e desfaz o
   desenho da Cátia (tradicional na 1ª quinzena + eventos 91xx na 2ª).

   ORDEM CORRETA HOJE:
     1. criar_eventos_virada.sql           -v COMMIT=1
     2. criar_cenario_12_2026_91xx.sql     -v COMMIT=1
     3. ajustar_cenario_desenho_catia.sql  -v COMMIT=1
   Mantido só como registro do caminho percorrido. Ver RELATORIO-RM-2026-11-28.md
   ============================================================================

/* ============================================================================
   CENÁRIO DE TESTE — folha 12/2026 · caixa 01/2027 · base RM_EXEMPLO2306
   ----------------------------------------------------------------------------
   Pedido da Cátia:
     "Uma folha de competência 12/2026 caixa 01/2027
      Hora extra 50%, hora extra 100%, DSR, adicional noturno,
      e nesta folha de exemplo vai ter 15 dias na jornada 220 e 15 dias na 210"

   Este é o MÊS PARTIDO da virada 6x1 -> 5x2 (EC 141/2026):
     período A · 01 a 15/12/2026 · divisor 220
     período B · 16 a 31/12/2026 · divisor 210

   ISOLAMENTO
     · competência 12/2026 está VAZIA nesta base (conferido: zero linhas)
     · nenhum funcionário criado — uso só CHAPA que já existe em PFUNC
     · toda linha leva marca: PMOTMUDSAL 'ZZ' / IDMOVTEMP 900xxx
     · roda em transação com interruptor
     · backup verificado: D:\backup_rm\RM_EXEMPLO2306_20261128_1837.bak

   COMO RODAR  (o valor vem de -v; se omitir, o script PARA com erro — de propósito,
                para nunca gravar por engano)
     ensaio:
        sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i criar_cenario_12_2026.sql -v COMMIT=0
     aplicar:
        sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i criar_cenario_12_2026.sql -v COMMIT=1
   DESFAZER: limpar_cenario_12_2026.sql -v COMMIT=1

   CALENDÁRIO de dezembro/2026 (conferido no motor do app):
     A · 13 úteis / 2 repousos     B · 11 úteis / 5 repousos     (24 uteis, 7 repousos)
============================================================================ */

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @COL smallint = 1, @ANO smallint = 2026, @MES smallint = 12, @PER smallint = 1,
        @CX_ANO smallint = 2027, @CX_MES smallint = 1,
        @MOTIVO varchar(2) = 'ZZ', @COMMIT bit = $(COMMIT);

PRINT '>>> MODO: ' + CASE WHEN @COMMIT=1 THEN 'APLICAR (commit)' ELSE 'ENSAIO (rollback)' END;
PRINT '>>> Competência 12/2026 · caixa 01/2027 · mês partido 220 -> 210';
PRINT '';

/* --------------------------------------------------------------------------
   0) ESTADO ANTES — prova de ponto de partida
-------------------------------------------------------------------------- */
PRINT '--- 0) jornada de cadastro ANTES (minutos; 13200=220h) ---';
SELECT RTRIM(CHAPA) AS CHAPA, JORNADAMENSAL AS JORNADA_MIN_ANTES, JORNADAMENSAL/60 AS HORAS
  FROM PFUNC WHERE CODCOLIGADA=@COL
   AND RTRIM(CHAPA) IN ('00001','00002','00005','00006','00008','00014','00017','00018')
 ORDER BY CHAPA;

BEGIN TRANSACTION;

/* --------------------------------------------------------------------------
   1) LIMPA RESÍDUO DE EXECUÇÃO ANTERIOR (ordem inversa das FKs)
-------------------------------------------------------------------------- */
DELETE FROM PFFINANC    WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER;
DELETE FROM AMOVFUNDIA  WHERE CODCOLIGADA=@COL AND IDMOVTEMP BETWEEN 900001 AND 900099;
DELETE FROM PFHSTSAL    WHERE CODCOLIGADA=@COL AND MOTIVO=@MOTIVO;
DELETE FROM PFPERFF     WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER;
IF EXISTS (SELECT 1 FROM PMOTMUDSAL WHERE CODCOLIGADA=@COL AND CODINTERNO=@MOTIVO)
    DELETE FROM PMOTMUDSAL WHERE CODCOLIGADA=@COL AND CODINTERNO=@MOTIVO;
PRINT '1) resíduo anterior limpo';

/* --------------------------------------------------------------------------
   2) MOTIVO DE ALTERAÇÃO DE JORNADA (CODINTERNO é varchar(2))
-------------------------------------------------------------------------- */
INSERT INTO PMOTMUDSAL (CODCOLIGADA, CODCLIENTE, CODINTERNO, DESCRICAO)
VALUES (@COL, @MOTIVO, @MOTIVO, '[TESTE] Virada 5x2 220->210');
PRINT '2) motivo ZZ criado';

/* --------------------------------------------------------------------------
   3) CADASTRO — JORNADAMENSAL em MINUTOS
        220 h = 13200   |   210 h = 12600
      O normal depois da virada é 210. Quem fica em 220 é de propósito:
      representa o cliente que NÃO atualizou o cadastro (erro real).
-------------------------------------------------------------------------- */
UPDATE PFUNC SET JORNADAMENSAL = 12600
 WHERE CODCOLIGADA=@COL AND RTRIM(CHAPA) IN ('00001','00002','00005','00006','00014','00017','00018');
UPDATE PFUNC SET JORNADAMENSAL = 13200
 WHERE CODCOLIGADA=@COL AND RTRIM(CHAPA) IN ('00008');
PRINT '3) cadastro: 7 em 210h, 1 em 220h (00008 = nao atualizado)';

/* --------------------------------------------------------------------------
   4) HISTÓRICO (PFHSTSAL) — a troca registrada ANTES de 16/12
      É daqui que o app tira a JORNADA_A (último registro anterior à data de
      mudança). JORNADA em MINUTOS.
      A chapa 00001 fica SEM histórico de propósito: é o caso em que a troca
      foi antecipada e o app não tem como saber que antes era 220.
-------------------------------------------------------------------------- */
INSERT INTO PFHSTSAL (CODCOLIGADA, CHAPA, DTMUDANCA, MOTIVO, NROSALARIO, JORNADA, DATADEREFERENCIA, IDAUMENTO)
SELECT @COL, P.CHAPA, '2026-12-01', @MOTIVO, 1,
       CASE WHEN RTRIM(P.CHAPA)='00008' THEN 13200 ELSE 13200 END,  -- 220 h antes da virada
       '2026-12-01', 0
  FROM PFUNC P
 WHERE P.CODCOLIGADA=@COL AND RTRIM(P.CHAPA) IN ('00002','00005','00006','00008','00014','00017','00018');
PRINT '4) histórico: ' + CAST(@@ROWCOUNT AS varchar) + ' linhas (00001 sem histórico, de proposito)';

/* --------------------------------------------------------------------------
   5) PFPERFF — cabeçalho do funcionário na competência
      MESCOMP = 12 (competência) e MESCAIXACOMUM = 1 (caixa de pagamento)
      ANOCAIXACOMUM = 2027 → é o "caixa 01/2027" que a Cátia pediu.
-------------------------------------------------------------------------- */
INSERT INTO PFPERFF (CODCOLIGADA, CHAPA, ANOCOMP, MESCOMP, NROPERIODO, ANOCAIXACOMUM, MESCAIXACOMUM)
SELECT @COL, CHAPA, @ANO, @MES, @PER, @CX_ANO, @CX_MES
  FROM PFUNC WHERE CODCOLIGADA=@COL
   AND RTRIM(CHAPA) IN ('00001','00002','00005','00006','00008','00014','00017','00018');
PRINT '5) PFPERFF: ' + CAST(@@ROWCOUNT AS varchar) + ' cabeçalhos (competência 12/2026, caixa 01/2027)';

/* --------------------------------------------------------------------------
   6) PONTO (AMOVFUNDIA) — de onde o app tira HORAS_A / HORAS_B
      NUMHORAS em MINUTOS. Antes de 16/12 = período A; 16/12 em diante = B.
      Sem ponto, o app não calcula (fica pendente) — foi descoberto na prática.
-------------------------------------------------------------------------- */
INSERT INTO AMOVFUNDIA (CODCOLIGADA, CHAPA, DATA, CODEVE, NUMHORAS, IDMOVTEMP) VALUES
  -- 00002 · HE 50% · 10 h em A (05/12) + 10 h em B (18/12)
  (@COL,'00002','2026-12-05','0082', 600, 900001),
  (@COL,'00002','2026-12-18','0082', 600, 900002),
  -- 00005 · HE 100% · 8 h em A + 4 h em B
  (@COL,'00005','2026-12-05','0083', 480, 900003),
  (@COL,'00005','2026-12-18','0083', 240, 900004),
  -- 00006 · adicional noturno · 40 h em A + 40 h em B
  (@COL,'00006','2026-12-05','0155',2400, 900005),
  (@COL,'00006','2026-12-18','0155',2400, 900006),
  -- 00014 · HE 50% · 6 h em A + 6 h em B
  (@COL,'00014','2026-12-05','0082', 360, 900007),
  (@COL,'00014','2026-12-18','0082', 360, 900008),
  -- 00018 · HE 100% · 3 h em A + 9 h em B (bem assimétrico)
  (@COL,'00018','2026-12-05','0083', 180, 900009),
  (@COL,'00018','2026-12-18','0083', 540, 900010),
  -- 00017 · adicional noturno · 20 h em A + 10 h em B
  (@COL,'00017','2026-12-05','0155',1200, 900011),
  (@COL,'00017','2026-12-18','0155', 600, 900012),
  -- 00008 · HE 100% · 5 h em A + 5 h em B
  (@COL,'00008','2026-12-05','0083', 300, 900013),
  (@COL,'00008','2026-12-18','0083', 300, 900014),
  -- 00001 · HE 50% · 12 h em A + 12 h em B
  (@COL,'00001','2026-12-05','0082', 720, 900015),
  (@COL,'00001','2026-12-18','0082', 720, 900016);
PRINT '6) ponto: ' + CAST(@@ROWCOUNT AS varchar) + ' batidas';

/* --------------------------------------------------------------------------
   7) FOLHA (PFFINANC) — HORA em MINUTOS, VALOR em reais
      Valor = o que o RM pagou em cada situação. O cálculo está documentado
      ao lado de cada linha; o esperado pelo app está em prever_cenario_12_2026.py

      REGRA:  valor A = horasA * (salario/220) * fator
              valor B = horasB * (salario/210) * fator
-------------------------------------------------------------------------- */
INSERT INTO PFFINANC (CODCOLIGADA, CHAPA, ANOCOMP, MESCOMP, NROPERIODO, CODEVENTO, HORA, VALOR) VALUES

  -- ── CORRETOS: o RM dividiu certo (metade por 220, metade por 210) ────────
  -- 00002  HE50  10h/220 + 10h/210  = 92,41 + 96,81 = 189,21
  (@COL,'00002',@ANO,@MES,@PER,'0082', 1200, 189.21),
  -- 00005  HE100  8h/220 + 4h/210   = 126,16 + 66,08 = 192,24
  (@COL,'00005',@ANO,@MES,@PER,'0083',  720, 192.24),
  -- 00006  ADN  40h/220 + 40h/210   =  29,11 + 30,49 =  59,60
  (@COL,'00006',@ANO,@MES,@PER,'0155', 4800,  59.60),
  -- 00014  HE50  6h/220 + 6h/210    = 108,85 + 114,03 = 222,87
  (@COL,'00014',@ANO,@MES,@PER,'0082',  720, 222.87),
  -- 00018  HE100  3h/220 + 9h/210   = 41,89 + 131,66 = 173,55
  (@COL,'00018',@ANO,@MES,@PER,'0083',  720, 173.55),

  -- ── ERRO: divisores invertidos (A com 210, B com 220) ───────────────────
  -- 00017  ADN  20h/210 + 10h/220   = 25,60 + 12,22 = 37,82  (correto 37,24)
  (@COL,'00017',@ANO,@MES,@PER,'0155', 1800,  37.82),

  -- ── ERRO: cadastro não atualizado, RM pagou tudo por 220 ────────────────
  -- 00008  HE100  10h/220           = 617,05  (correto 631,74)
  (@COL,'00008',@ANO,@MES,@PER,'0083',  600, 617.05),

  -- ── ERRO: troca antecipada, RM pagou tudo por 210 ───────────────────────
  -- 00001  HE50  24h/210            = 547,34  (correto 534,90)
  (@COL,'00001',@ANO,@MES,@PER,'0082', 1440, 547.34),

  -- ── DSR (0102 DESCANSO SEMANAL REMUNERADO) ──────────────────────────────
  -- Fórmula do app (método mês): variáveis / 24 úteis * 7 repousos
  (@COL,'00002',@ANO,@MES,@PER,'0102',    0,  55.19),  -- correto
  (@COL,'00005',@ANO,@MES,@PER,'0102',    0,  56.07),  -- correto
  (@COL,'00006',@ANO,@MES,@PER,'0102',    0,  17.38),  -- correto
  (@COL,'00018',@ANO,@MES,@PER,'0102',    0,  50.62),  -- correto
  (@COL,'00017',@ANO,@MES,@PER,'0102',    0,  10.86),  -- correto (sobre o valor devido)
  (@COL,'00008',@ANO,@MES,@PER,'0102',    0, 184.26),  -- correto
  (@COL,'00001',@ANO,@MES,@PER,'0102',    0, 156.01),  -- correto
  -- 00014: DSR 20% a menos do que deveria (52,01 vs 65,01) → o app deve acusar
  (@COL,'00014',@ANO,@MES,@PER,'0102',    0,  52.01);
PRINT '7) folha: ' + CAST(@@ROWCOUNT AS varchar) + ' lançamentos (eventos + DSR)';

/* --------------------------------------------------------------------------
   8) CONFERÊNCIA DENTRO DA TRANSAÇÃO
-------------------------------------------------------------------------- */
PRINT '';
PRINT '--- 8) o que foi gravado (ainda na transação) ---';
SELECT RTRIM(F.CHAPA) AS CHAPA, RTRIM(F.CODEVENTO) AS EV, F.HORA AS MIN, F.VALOR,
       P.JORNADAMENSAL/60 AS JORNADA_CAD,
       ISNULL((SELECT SUM(D.NUMHORAS)/60.0 FROM AMOVFUNDIA D
                WHERE D.CODCOLIGADA=F.CODCOLIGADA AND D.CHAPA=F.CHAPA
                  AND D.DATA BETWEEN '2026-12-01' AND '2026-12-15'
                  AND D.CODEVE=F.CODEVENTO),0) AS H_PERIODO_A,
       ISNULL((SELECT SUM(D.NUMHORAS)/60.0 FROM AMOVFUNDIA D
                WHERE D.CODCOLIGADA=F.CODCOLIGADA AND D.CHAPA=F.CHAPA
                  AND D.DATA BETWEEN '2026-12-16' AND '2026-12-31'
                  AND D.CODEVE=F.CODEVENTO),0) AS H_PERIODO_B
  FROM PFFINANC F
  JOIN PFUNC P ON P.CODCOLIGADA=F.CODCOLIGADA AND P.CHAPA=F.CHAPA
 WHERE F.CODCOLIGADA=@COL AND F.ANOCOMP=@ANO AND F.MESCOMP=@MES AND F.NROPERIODO=@PER
 ORDER BY F.CHAPA, F.CODEVENTO;

PRINT '';
PRINT '--- caixa da competência ---';
SELECT RTRIM(CHAPA) AS CHAPA, ANOCOMP, MESCOMP, ANOCAIXACOMUM AS CAIXA_ANO,
       MESCAIXACOMUM AS CAIXA_MES FROM PFPERFF
 WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES ORDER BY CHAPA;

PRINT '';
IF @COMMIT = 1
BEGIN
    COMMIT TRANSACTION;
    PRINT '>>> COMMIT — folha 12/2026 (caixa 01/2027) gravada em RM_EXEMPLO2306';
    PRINT '>>> Desfazer: limpar_cenario_12_2026.sql -v COMMIT=1';
END
ELSE
BEGIN
    ROLLBACK TRANSACTION;
    PRINT '>>> ROLLBACK — nada foi gravado. Use -v COMMIT=1 para aplicar.';
END
