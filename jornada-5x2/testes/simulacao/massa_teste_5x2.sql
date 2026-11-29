/* ============================================================================
   MASSA DE TESTE — virada 6x1 → 5x2 · dezembro/2026
   ----------------------------------------------------------------------------
   Base alvo: a cópia DESCARTÁVEL de teste (por padrão RM_TESTE_RESTORE).
   A base é recriada por preparar_base_teste.py a partir do backup da
   RM_EXEMPLO2306. Nenhuma base protegida é tocada.

   Cenários plantados (todos com desfecho conhecido):

     chapa 2026/12  cadastro  histórico      o que o app deve dizer
     ----- --------  --------  -------------- ------------------------------
     00002 HE 50%    210 h     210 em 16/12   OK (metade ÷220, metade ÷210)
     00005 HE 100%   210 h     210 em 01/12   DIVERGE (troca antecipada)
     00006 ADN 20%   220 h     sem troca      DIVERGE (não atualizou)
     00007 ATRASO    220 h     sem troca      OK (atraso é em dias/valor fixo)

   Interruptor: COMMIT = 0 valida e desfaz | = 1 grava de verdade.
   Rodar ensaio (padrão):
     sqlcmd -S localhost -d RM_TESTE_RESTORE -E -b -W -i massa_teste_5x2.sql
   Rodar aplicando:
     sqlcmd -S localhost -d RM_TESTE_RESTORE -E -b -W -i massa_teste_5x2.sql -v COMMIT=1
============================================================================ */

:setvar COMMIT 0
SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @COL   smallint = 1,
        @ANO   smallint = 2026,
        @MES   smallint = 12,
        @PER   smallint = 1,
        @COMMIT bit     = $(COMMIT);  -- 0 = ensaio (rollback) | 1 = aplica

PRINT '>>> MODO: ' + CASE WHEN @COMMIT = 1 THEN 'APLICAR (commit)' ELSE 'ENSAIO (rollback)' END;
PRINT '';

BEGIN TRANSACTION;

/* --------------------------------------------------------------------------
   1) PFPERFF — cabeçalho funcionário × competência (obrigatório antes da folha)
-------------------------------------------------------------------------- */
INSERT INTO PFPERFF (CODCOLIGADA, CHAPA, ANOCOMP, MESCOMP, NROPERIODO)
SELECT @COL, CHAPA, @ANO, @MES, @PER
  FROM PFUNC
 WHERE CODCOLIGADA = @COL
   AND CHAPA IN ('00002','00005','00006','00007')
   AND NOT EXISTS (SELECT 1 FROM PFPERFF P
                    WHERE P.CODCOLIGADA = @COL AND P.CHAPA = PFUNC.CHAPA
                      AND P.ANOCOMP = @ANO AND P.MESCOMP = @MES AND P.NROPERIODO = @PER);
PRINT 'PFPERFF inseridos: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   2) Cadastro — jornada no PFUNC (em MINUTOS: 210h = 12600, 220h = 13200)
-------------------------------------------------------------------------- */
UPDATE PFUNC SET JORNADAMENSAL = 12600 WHERE CODCOLIGADA = @COL AND CHAPA IN ('00002','00005');
UPDATE PFUNC SET JORNADAMENSAL = 13200 WHERE CODCOLIGADA = @COL AND CHAPA IN ('00006','00007');
PRINT 'PFUNC atualizados: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   3) Histórico — quando a jornada foi trocada (data errada = erro de cálculo)
-------------------------------------------------------------------------- */
DELETE FROM PFHSTSAL WHERE CODCOLIGADA = @COL AND CHAPA IN ('00002','00005')
                       AND DTMUDANCA >= '2026-01-01';

INSERT INTO PFHSTSAL (CODCOLIGADA, CHAPA, DTMUDANCA, MOTIVO, NROSALARIO, JORNADA,
                      DATADEREFERENCIA, IDAUMENTO)
VALUES
  (@COL, '00002', '2026-12-16', '05', 1, 210,  '2026-12-16', 0),  -- na data certa
  (@COL, '00005', '2026-12-01', '05', 1, 210,  '2026-12-01', 0);  -- antecipada (erro)
PRINT 'PFHSTSAL inseridos: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   3) Ponto (AMOVFUNDIA) — é de onde o app tira as horas A e B.
      Sem ponto, HORAS_A/HORAS_B saem NULL e o app não calcula:
      fica tudo "PENDENTE". Descoberto na prática, não na documentação.
      NUMHORAS em MINUTOS. Data < 16/12 vai para o período A.
-------------------------------------------------------------------------- */
DELETE FROM AMOVFUNDIA WHERE CODCOLIGADA = @COL AND YEAR(DATA) = @ANO;

INSERT INTO AMOVFUNDIA (CODCOLIGADA, CHAPA, DATA, CODEVE, NUMHORAS, IDMOVTEMP) VALUES
  (@COL, '00002', '2026-12-05', '0082',  600, 900001),   -- 10 h antes  -> A
  (@COL, '00002', '2026-12-18', '0082',  600, 900002),   -- 10 h depois -> B
  (@COL, '00005', '2026-12-05', '0083',  480, 900003),   --  8 h antes
  (@COL, '00005', '2026-12-18', '0083',  240, 900004),   --  4 h depois
  (@COL, '00006', '2026-12-05', '0155', 2400, 900005),   -- 40 h antes
  (@COL, '00006', '2026-12-18', '0155', 2400, 900006),   -- 40 h depois
  (@COL, '00007', '2026-12-05', '0163',   90, 900007);   -- 1,5 h antes (atraso)
PRINT 'AMOVFUNDIA inseridos: ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   4) Folha — HORA em MINUTOS.
      Valor esperado calculado à mão para cada cenário:
       00002 HE50  10h A + 10h B ÷220/÷210 = 189,21
       00005 HE100  8h A +  4h B com RM lendo 210 = 198,25  (deveria ser 192,24)
       00006 ADN   40h A + 40h B com RM lendo 220 =  58,21  (deveria ser 59,60)
       00007 ATRASO 1,5h ÷220                     =   3,39  (correto)
-------------------------------------------------------------------------- */
DELETE FROM PFFINANC WHERE CODCOLIGADA = @COL AND ANOCOMP = @ANO AND MESCOMP = @MES;

INSERT INTO PFFINANC (CODCOLIGADA, CHAPA, ANOCOMP, MESCOMP, NROPERIODO,
                      CODEVENTO, HORA, VALOR)
VALUES
  (@COL, '00002', @ANO, @MES, @PER, '0082', 1200, 189.21),
  (@COL, '00005', @ANO, @MES, @PER, '0083',  720, 198.25),
  (@COL, '00006', @ANO, @MES, @PER, '0155', 4800,  58.21),
  (@COL, '00007', @ANO, @MES, @PER, '0163',   90,   3.39);
PRINT 'PFFINANC inseridos: ' + CAST(@@ROWCOUNT AS varchar);
PRINT '';

/* --------------------------------------------------------------------------
   5) CONFERÊNCIA DENTRO DA TRANSAÇÃO — prova que gravou o esperado
-------------------------------------------------------------------------- */
PRINT '--- o que está na folha de dez/2026 (ainda na transação) ---';
SELECT F.CHAPA,
       RTRIM(P.NOME)                     AS NOME,
       F.CODEVENTO,
       F.HORA                            AS MINUTOS,
       F.VALOR,
       P.JORNADAMENSAL                   AS JORNADA_CADASTRO_MIN,
       CASE WHEN P.JORNADAMENSAL < 1000 THEN P.JORNADAMENSAL
            ELSE P.JORNADAMENSAL / 60.0 END AS JORNADA_H
  FROM PFFINANC F
  JOIN PFUNC P ON P.CODCOLIGADA = F.CODCOLIGADA AND P.CHAPA = F.CHAPA
 WHERE F.CODCOLIGADA = @COL AND F.ANOCOMP = @ANO AND F.MESCOMP = @MES
 ORDER BY F.CHAPA;

PRINT '--- histórico de jornada 2026 ---';
SELECT CHAPA, CONVERT(varchar(10), DTMUDANCA, 103) AS DATA_TROCA, JORNADA, MOTIVO
  FROM PFHSTSAL
 WHERE CODCOLIGADA = @COL AND DTMUDANCA >= '2026-01-01'
 ORDER BY CHAPA;

/* -------------------------------------------------------------------------- */
IF @COMMIT = 1
BEGIN
    COMMIT TRANSACTION;
    PRINT '>>> COMMIT — massa gravada em RM_SIMULACAO';
END
ELSE
BEGIN
    ROLLBACK TRANSACTION;
    PRINT '>>> ROLLBACK — nada gravado. Mude @COMMIT para 1 para aplicar.';
END
