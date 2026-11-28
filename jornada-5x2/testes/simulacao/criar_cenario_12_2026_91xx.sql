/* ============================================================================
   CENÁRIO DE TESTE — folha 12/2026 · caixa 01/2027 · base RM_EXEMPLO2306
   USANDO OS EVENTOS DA VIRADA (91xx) — divisor 220 na 1a quinzena, 210 na 2a
   ----------------------------------------------------------------------------
   Pedido da Cátia:
     "Uma folha de competência 12/2026 caixa 01/2027
      Hora extra 50%, hora extra 100%, DSR, adicional noturno,
      e nesta folha de exemplo vai ter 15 dias na jornada 220 e 15 dias na 210"

   POR QUE EVENTOS SEPARADOS
     Um evento único usa a jornada do cadastro para o MÊS INTEIRO — não divide
     15 dias por 220 e 15 por 210. Por isso existe um par de eventos por verba:
       9101 HE 50%  1a quinzena ÷220      9102 HE 50%  2a quinzena ÷210
       9103 HE 100% 1a quinzena ÷220      9104 HE 100% 2a quinzena ÷210
       9105 ADN     1a quinzena ÷220      9106 ADN     2a quinzena ÷210
       9107 DSR sobre variáveis 1a quinzena
       9108 DSR sobre variáveis 2a quinzena
     As fórmulas estão em GFORMULA (9110..9141) e usam divisor FIXO no texto.

   O QUE ESTE SCRIPT GRAVA
     AMOVFUNDIA  ponto — CODEVE 910x na 1a quinzena, 910x+1 na 2a
     PFFINANC    ficha — valor que a fórmula do RM produz em cada evento

   ISOLAMENTO
     · competência 12/2026 (vazia antes), nenhum funcionário criado
     · marca: IDMOVTEMP 900xxx · PMOTMUDSAL 'ZZ'
     · backup verificado: D:\backup_rm\RM_EXEMPLO2306_20261128_1837.bak

   COMO RODAR  (sem -v o script PARA — proteção contra gravar por engano)
     ensaio:  sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i criar_cenario_12_2026_91xx.sql -v COMMIT=0
     aplicar: sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i criar_cenario_12_2026_91xx.sql -v COMMIT=1
   DESFAZER: limpar_cenario_12_2026.sql -v COMMIT=1
============================================================================ */

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @COL smallint = 1, @ANO smallint = 2026, @MES smallint = 12, @PER smallint = 1,
        @CX_ANO smallint = 2027, @CX_MES smallint = 1,
        @MOTIVO varchar(2) = 'ZZ', @COMMIT bit = $(COMMIT);

PRINT '>>> MODO: ' + CASE WHEN @COMMIT=1 THEN 'APLICAR (commit)' ELSE 'ENSAIO (rollback)' END;
PRINT '>>> Competência 12/2026 · caixa 01/2027 · eventos 91xx (÷220 na 1a, ÷210 na 2a)';
PRINT '';

PRINT '--- 0) os eventos 91xx existem? (tem que dar 8) ---';
SELECT COUNT(*) AS eventos_91xx FROM PEVENTO WHERE CODCOLIGADA=@COL AND CODIGO LIKE '91%';

BEGIN TRANSACTION;

/* --------------------------------------------------------------------------
   1) LIMPA RESÍDUO (ordem inversa das FKs)
-------------------------------------------------------------------------- */
DELETE FROM PFFINANC   WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER;
DELETE FROM AMOVFUNDIA WHERE CODCOLIGADA=@COL AND IDMOVTEMP BETWEEN 900001 AND 900099;
DELETE FROM PFHSTSAL   WHERE CODCOLIGADA=@COL AND MOTIVO=@MOTIVO;
DELETE FROM PFPERFF    WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER;
IF EXISTS (SELECT 1 FROM PMOTMUDSAL WHERE CODCOLIGADA=@COL AND CODINTERNO=@MOTIVO)
    DELETE FROM PMOTMUDSAL WHERE CODCOLIGADA=@COL AND CODINTERNO=@MOTIVO;
PRINT '1) resíduo anterior limpo';

/* --------------------------------------------------------------------------
   2) MOTIVO DE ALTERAÇÃO DE JORNADA
-------------------------------------------------------------------------- */
INSERT INTO PMOTMUDSAL (CODCOLIGADA, CODCLIENTE, CODINTERNO, DESCRICAO)
VALUES (@COL, @MOTIVO, @MOTIVO, '[TESTE] Virada 5x2 220->210');
PRINT '2) motivo ZZ criado';

/* --------------------------------------------------------------------------
   3) CADASTRO — JORNADAMENSAL em MINUTOS (210h = 12600 | 220h = 13200)
      00008 fica em 220 de propósito: cliente que NÃO atualizou o cadastro.
-------------------------------------------------------------------------- */
UPDATE PFUNC SET JORNADAMENSAL = 12600
 WHERE CODCOLIGADA=@COL AND RTRIM(CHAPA) IN ('00001','00002','00005','00006','00014','00017','00018');
UPDATE PFUNC SET JORNADAMENSAL = 13200
 WHERE CODCOLIGADA=@COL AND RTRIM(CHAPA)='00008';
PRINT '3) cadastro: 7 em 210h, 1 em 220h (00008)';

/* --------------------------------------------------------------------------
   4) HISTÓRICO — jornada ANTES da virada (o app tira JORNADA_A daqui)
      00001 fica de fora: representa troca antecipada sem registro anterior.
-------------------------------------------------------------------------- */
INSERT INTO PFHSTSAL (CODCOLIGADA, CHAPA, DTMUDANCA, MOTIVO, NROSALARIO, JORNADA, DATADEREFERENCIA, IDAUMENTO)
SELECT @COL, P.CHAPA, '2026-12-01', @MOTIVO, 1, 13200, '2026-12-01', 0
  FROM PFUNC P
 WHERE P.CODCOLIGADA=@COL AND RTRIM(P.CHAPA) IN ('00002','00005','00006','00008','00014','00017','00018');
PRINT '4) histórico: ' + CAST(@@ROWCOUNT AS varchar) + ' linhas';

/* --------------------------------------------------------------------------
   5) PFPERFF — competência 12/2026, caixa 01/2027
-------------------------------------------------------------------------- */
INSERT INTO PFPERFF (CODCOLIGADA, CHAPA, ANOCOMP, MESCOMP, NROPERIODO, ANOCAIXACOMUM, MESCAIXACOMUM)
SELECT @COL, CHAPA, @ANO, @MES, @PER, @CX_ANO, @CX_MES
  FROM PFUNC WHERE CODCOLIGADA=@COL
   AND RTRIM(CHAPA) IN ('00001','00002','00005','00006','00008','00014','00017','00018');
PRINT '5) PFPERFF: ' + CAST(@@ROWCOUNT AS varchar) + ' (competência 12/2026, caixa 01/2027)';

/* --------------------------------------------------------------------------
   6) PONTO — a 1a quinzena lança no evento ...01, a 2a no evento ...02
      NUMHORAS em MINUTOS. DATA < 16/12 → período A; >= 16/12 → período B.
-------------------------------------------------------------------------- */
INSERT INTO AMOVFUNDIA (CODCOLIGADA, CHAPA, DATA, CODEVE, NUMHORAS, IDMOVTEMP) VALUES
  -- 00002 · HE 50% · 10 h em A + 10 h em B
  (@COL,'00002','2026-12-05','9101', 600, 900001),
  (@COL,'00002','2026-12-18','9102', 600, 900002),
  -- 00005 · HE 100% · 8 h em A + 4 h em B
  (@COL,'00005','2026-12-05','9103', 480, 900003),
  (@COL,'00005','2026-12-18','9104', 240, 900004),
  -- 00006 · ADN · 40 h em A + 40 h em B
  (@COL,'00006','2026-12-05','9105',2400, 900005),
  (@COL,'00006','2026-12-18','9106',2400, 900006),
  -- 00014 · HE 50% · 6 h em A + 6 h em B
  (@COL,'00014','2026-12-05','9101', 360, 900007),
  (@COL,'00014','2026-12-18','9102', 360, 900008),
  -- 00018 · HE 100% · 3 h em A + 9 h em B
  (@COL,'00018','2026-12-05','9103', 180, 900009),
  (@COL,'00018','2026-12-18','9104', 540, 900010),
  -- 00017 · ADN · 20 h em A + 10 h em B
  (@COL,'00017','2026-12-05','9105',1200, 900011),
  (@COL,'00017','2026-12-18','9106', 600, 900012),
  -- 00008 · HE 100% · 5 h em A + 5 h em B
  (@COL,'00008','2026-12-05','9103', 300, 900013),
  (@COL,'00008','2026-12-18','9104', 300, 900014),
  -- 00001 · HE 50% · 12 h em A + 12 h em B
  (@COL,'00001','2026-12-05','9101', 720, 900015),
  (@COL,'00001','2026-12-18','9102', 720, 900016);
PRINT '6) ponto: ' + CAST(@@ROWCOUNT AS varchar) + ' batidas';

/* --------------------------------------------------------------------------
   7) FICHA (PFFINANC) — HORA em minutos, VALOR em reais
      O valor é o que a FÓRMULA do evento produz:
        evento A:  (minutos/60) * (salario/220) * fator
        evento B:  (minutos/60) * (salario/210) * fator
      DSR: (valor A / 13 * 2) + (valor B / 11 * 5)

      Os casos com ERRO reproduzem defeitos reais de cliente:
        00017  divisores trocados (A com 210, B com 220)
        00008  cadastro em 220: RM dividiu tudo por 220
        00001  troca antecipada: RM dividiu tudo por 210
        00014  DSR 20% abaixo do devido (eventos corretos)
-------------------------------------------------------------------------- */
INSERT INTO PFFINANC (CODCOLIGADA, CHAPA, ANOCOMP, MESCOMP, NROPERIODO, CODEVENTO, HORA, VALOR) VALUES
  -- 00002  HE50 correta
  (@COL,'00002',@ANO,@MES,@PER,'9101', 600,   92.41),
  (@COL,'00002',@ANO,@MES,@PER,'9102', 600,   96.81),
  (@COL,'00002',@ANO,@MES,@PER,'9107',   0,   14.22),
  (@COL,'00002',@ANO,@MES,@PER,'9108',   0,   44.00),
  -- 00005  HE100 correta
  (@COL,'00005',@ANO,@MES,@PER,'9103', 480,  126.16),
  (@COL,'00005',@ANO,@MES,@PER,'9104', 240,   66.08),
  (@COL,'00005',@ANO,@MES,@PER,'9107',   0,   19.41),
  (@COL,'00005',@ANO,@MES,@PER,'9108',   0,   30.04),
  -- 00006  ADN correto
  (@COL,'00006',@ANO,@MES,@PER,'9105',2400,   29.11),
  (@COL,'00006',@ANO,@MES,@PER,'9106',2400,   30.49),
  (@COL,'00006',@ANO,@MES,@PER,'9107',   0,    4.48),
  (@COL,'00006',@ANO,@MES,@PER,'9108',   0,   13.86),
  -- 00014  eventos corretos, DSR 20% abaixo
  (@COL,'00014',@ANO,@MES,@PER,'9101', 360,  108.85),
  (@COL,'00014',@ANO,@MES,@PER,'9102', 360,  114.03),
  (@COL,'00014',@ANO,@MES,@PER,'9107',   0,   13.40),
  (@COL,'00014',@ANO,@MES,@PER,'9108',   0,   41.46),
  -- 00018  HE100 correta (bem assimétrica)
  (@COL,'00018',@ANO,@MES,@PER,'9103', 180,   41.89),
  (@COL,'00018',@ANO,@MES,@PER,'9104', 540,  131.66),
  (@COL,'00018',@ANO,@MES,@PER,'9107',   0,    6.44),
  (@COL,'00018',@ANO,@MES,@PER,'9108',   0,   59.85),
  -- 00017  ERRO: divisores trocados
  (@COL,'00017',@ANO,@MES,@PER,'9105',1200,   25.60),
  (@COL,'00017',@ANO,@MES,@PER,'9106', 600,   12.22),
  (@COL,'00017',@ANO,@MES,@PER,'9107',   0,    3.76),
  (@COL,'00017',@ANO,@MES,@PER,'9108',   0,    5.82),
  -- 00008  ERRO: cadastro em 220, RM dividiu tudo por 220
  (@COL,'00008',@ANO,@MES,@PER,'9103', 300,  308.52),
  (@COL,'00008',@ANO,@MES,@PER,'9104', 300,  308.52),
  (@COL,'00008',@ANO,@MES,@PER,'9107',   0,   47.46),
  (@COL,'00008',@ANO,@MES,@PER,'9108',   0,  146.91),
  -- 00001  ERRO: troca antecipada, RM dividiu tudo por 210
  (@COL,'00001',@ANO,@MES,@PER,'9101', 720,  273.67),
  (@COL,'00001',@ANO,@MES,@PER,'9102', 720,  273.67),
  (@COL,'00001',@ANO,@MES,@PER,'9107',   0,   40.19),
  (@COL,'00001',@ANO,@MES,@PER,'9108',   0,  124.40);
PRINT '7) ficha: ' + CAST(@@ROWCOUNT AS varchar) + ' lançamentos';

/* --------------------------------------------------------------------------
   8) CONFERÊNCIA DENTRO DA TRANSAÇÃO
-------------------------------------------------------------------------- */
PRINT '';
PRINT '--- 8) o que foi gravado ---';
SELECT RTRIM(F.CHAPA) AS CHAPA, RTRIM(F.CODEVENTO) AS EVENTO, F.HORA AS MIN, F.VALOR,
       P.JORNADAMENSAL/60 AS JORNADA_CAD,
       ISNULL((SELECT SUM(D.NUMHORAS)/60.0 FROM AMOVFUNDIA D
                WHERE D.CODCOLIGADA=F.CODCOLIGADA AND D.CHAPA=F.CHAPA
                  AND D.DATA BETWEEN '2026-12-01' AND '2026-12-15'
                  AND D.CODEVE=F.CODEVENTO),0) AS H_A,
       ISNULL((SELECT SUM(D.NUMHORAS)/60.0 FROM AMOVFUNDIA D
                WHERE D.CODCOLIGADA=F.CODCOLIGADA AND D.CHAPA=F.CHAPA
                  AND D.DATA BETWEEN '2026-12-16' AND '2026-12-31'
                  AND D.CODEVE=F.CODEVENTO),0) AS H_B
  FROM PFFINANC F
  JOIN PFUNC P ON P.CODCOLIGADA=F.CODCOLIGADA AND P.CHAPA=F.CHAPA
 WHERE F.CODCOLIGADA=@COL AND F.ANOCOMP=@ANO AND F.MESCOMP=@MES AND F.NROPERIODO=@PER
 ORDER BY F.CHAPA, F.CODEVENTO;

PRINT '';
IF @COMMIT = 1
BEGIN
    COMMIT TRANSACTION;
    PRINT '>>> COMMIT — cenário 12/2026 gravado com os eventos 91xx.';
END
ELSE
BEGIN
    ROLLBACK TRANSACTION;
    PRINT '>>> ROLLBACK — nada foi gravado. Use -v COMMIT=1.';
END
