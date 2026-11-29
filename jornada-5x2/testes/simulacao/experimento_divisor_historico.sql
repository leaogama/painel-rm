/* ============================================================================
   EXPERIMENTO: qual divisor o RM usou no cálculo histórico?
   ----------------------------------------------------------------------------
   O evento 0082 (HORA EXTRA 50%) NAO tem formula no cadastro. Entao o RM
   calculou o valor usando a jornada do cadastro no momento do cálculo.

   Isso permite DEDUZIR o divisor que o motor usou, sem executar nada:

       VALOR      = (HORA/60) x (SALARIO / JORNADA) x 1.5
       JORNADA    = (HORA/60) x SALARIO x 1.5 / VALOR

   O salário de cada competência vem de PFHSTSAL (histórico salarial, com data).

   Comparo o divisor deduzido com:
     (a) a jornada do histórico (PFHSTSAL) válida NA DATA da competência
     (b) a jornada do cadastro hoje (PFUNC.JORNADAMENSAL / 60)

   Se (a) bater e (b) não, o motor lê o histórico por data -> o cenário A é seguro.
   Se (b) bater e (a) não, o motor lê o valor corrente -> o cenário A corrompe.
   Só leitura.
============================================================================ */
SET NOCOUNT ON;

WITH base AS (
  SELECT F.CHAPA, F.ANOCOMP, F.MESCOMP, F.NROPERIODO, F.HORA,
         CAST(F.VALOR AS decimal(18,6)) AS VALOR,
         /* salário válido na competência (último histórico até o fim do mês) */
         (SELECT TOP 1 S.SALARIO
            FROM PFHSTSAL S
           WHERE S.CODCOLIGADA = F.CODCOLIGADA AND S.CHAPA = F.CHAPA
             AND S.DTMUDANCA <= DATEFROMPARTS(F.ANOCOMP, F.MESCOMP, 1)
           ORDER BY S.DTMUDANCA DESC) AS SALARIO,
         /* jornada do histórico válida na competência */
         (SELECT TOP 1 S.JORNADA
            FROM PFHSTSAL S
           WHERE S.CODCOLIGADA = F.CODCOLIGADA AND S.CHAPA = F.CHAPA
             AND S.DTMUDANCA <= DATEFROMPARTS(F.ANOCOMP, F.MESCOMP, 1)
             AND ISNULL(S.JORNADA,0) > 0
           ORDER BY S.DTMUDANCA DESC) AS JORN_HIST,
         /* jornada do cadastro hoje */
         (SELECT P.JORNADAMENSAL FROM PFUNC P
           WHERE P.CODCOLIGADA = F.CODCOLIGADA AND P.CHAPA = F.CHAPA) AS JORN_HOJE
    FROM PFFINANC F
   WHERE F.CODCOLIGADA = 1 AND F.CODEVENTO = '0082'
     AND F.ANOCOMP < 2026 AND F.HORA > 0 AND F.VALOR > 0
), calc AS (
  SELECT *,
         CAST((HORA / 60.0) * SALARIO * 1.5 / VALOR AS decimal(12,2)) AS DIV_DEDUZIDO,
         CAST(JORN_HIST / 60.0 AS decimal(12,2)) AS DIV_HIST,
         CAST(JORN_HOJE / 60.0 AS decimal(12,2)) AS DIV_HOJE
    FROM base
   WHERE SALARIO > 0
)
SELECT TOP 25
       CHAPA, ANOCOMP, MESCOMP AS MES, HORA,
       CAST(SALARIO AS decimal(10,2)) AS SALARIO,
       DIV_DEDUZIDO AS DIVISOR_DEDUZIDO,
       DIV_HIST       AS DIV_HISTORICO,
       DIV_HOJE       AS DIV_CADASTRO_HOJE,
       CASE WHEN ABS(DIV_DEDUZIDO - DIV_HIST) <= 0.05 THEN 'HISTORICO'
            WHEN ABS(DIV_DEDUZIDO - DIV_HOJE) <= 0.05 THEN 'CADASTRO HOJE'
            ELSE 'nenhum dos dois' END AS BATE_COM
  FROM calc
 WHERE DIV_DEDUZIDO BETWEEN 50 AND 400
 ORDER BY CHAPA, ANOCOMP, MESCOMP;

PRINT '';
PRINT '--- resumo: com o que o divisor deduzido bate ---';
WITH base AS (
  SELECT F.CHAPA, F.ANOCOMP, F.MESCOMP, F.HORA,
         CAST(F.VALOR AS decimal(18,6)) AS VALOR,
         (SELECT TOP 1 S.SALARIO FROM PFHSTSAL S
           WHERE S.CODCOLIGADA=F.CODCOLIGADA AND S.CHAPA=F.CHAPA
             AND S.DTMUDANCA <= DATEFROMPARTS(F.ANOCOMP,F.MESCOMP,1)
           ORDER BY S.DTMUDANCA DESC) AS SALARIO,
         (SELECT TOP 1 S.JORNADA FROM PFHSTSAL S
           WHERE S.CODCOLIGADA=F.CODCOLIGADA AND S.CHAPA=F.CHAPA
             AND S.DTMUDANCA <= DATEFROMPARTS(F.ANOCOMP,F.MESCOMP,1) AND ISNULL(S.JORNADA,0)>0
           ORDER BY S.DTMUDANCA DESC) AS JORN_HIST,
         (SELECT P.JORNADAMENSAL FROM PFUNC P
           WHERE P.CODCOLIGADA=F.CODCOLIGADA AND P.CHAPA=F.CHAPA) AS JORN_HOJE
    FROM PFFINANC F
   WHERE F.CODCOLIGADA=1 AND F.CODEVENTO='0082' AND F.ANOCOMP<2026 AND F.HORA>0 AND F.VALOR>0
), calc AS (
  SELECT CAST((HORA/60.0)*SALARIO*1.5/VALOR AS decimal(12,2)) AS DIV_DED,
         CAST(JORN_HIST/60.0 AS decimal(12,2)) AS DIV_HIST,
         CAST(JORN_HOJE/60.0 AS decimal(12,2)) AS DIV_HOJE
    FROM base WHERE SALARIO>0
)
SELECT CASE WHEN ABS(DIV_DED-DIV_HIST)<=0.05 THEN '1. bate com o HISTORICO por data'
            WHEN ABS(DIV_DED-DIV_HOJE)<=0.05 THEN '2. bate com o CADASTRO de hoje'
            WHEN DIV_HIST = DIV_HOJE            THEN '3. os dois sao iguais (nao decide)'
            ELSE '4. nenhum (salario/jornada de outra fonte)' END AS RESULTADO,
       COUNT(*) AS linhas
  FROM calc WHERE DIV_DED BETWEEN 50 AND 400
 GROUP BY CASE WHEN ABS(DIV_DED-DIV_HIST)<=0.05 THEN '1. bate com o HISTORICO por data'
               WHEN ABS(DIV_DED-DIV_HOJE)<=0.05 THEN '2. bate com o CADASTRO de hoje'
               WHEN DIV_HIST = DIV_HOJE            THEN '3. os dois sao iguais (nao decide)'
               ELSE '4. nenhum (salario/jornada de outra fonte)' END
 ORDER BY 1;
