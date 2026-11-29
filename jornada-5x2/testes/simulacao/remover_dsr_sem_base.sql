/* ============================================================================
   REMOVE DSR SEM BASE DE CÁLCULO
   ----------------------------------------------------------------------------
   Quando o app passou a ler INCDSR da base (PEVENTO) em vez de usar a caixinha
   "gera DSR" escrita à mão, apareceu uma inconsistência no cenário de teste:

     00006  40 h + 40 h de ADN, R$ 59,60, DSR lançado de R$ 18,34
     00017  20 h + 10 h de ADN, R$ 37,82, DSR lançado de R$  9,58

   Os dois têm APENAS adicional noturno. E o evento 0155 tem INCDSR=0 na base
   (ver jornada-5x2/ESPECIFICACAO-verificada.md §2). Ou seja: esses dois DSR
   não têm base legal de cálculo — foram semeados por engano quando eu ainda
   montava o cenário com a caixinha marcada.

   O QUE FAZ
     Remove as linhas de PFFINANC do evento 0102 (DSR) dos funcionários que
     não têm nenhum evento com INCDSR=1 no período. Não toca em mais nada.

   COMO RODAR
     ensaio:  sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i remover_dsr_sem_base.sql -v COMMIT=0
     aplicar: sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i remover_dsr_sem_base.sql -v COMMIT=1
============================================================================ */

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @COL smallint = 1, @COMMIT bit = $(COMMIT);

PRINT '>>> MODO: ' + CASE WHEN @COMMIT=1 THEN 'APLICAR (commit)' ELSE 'ENSAIO (rollback)' END;
PRINT '';

/* Quem tem DSR lançado mas nenhum evento com INCDSR=1 na mesma competência */
IF OBJECT_ID('tempdb..#semBase') IS NOT NULL DROP TABLE #semBase;
SELECT D.CODCOLIGADA, D.CHAPA, D.ANOCOMP, D.MESCOMP, D.NROPERIODO
  INTO #semBase
  FROM PFFINANC D
 WHERE D.CODCOLIGADA = @COL
   AND D.CODEVENTO = '0102'
   AND NOT EXISTS (
        SELECT 1
          FROM PFFINANC V
          JOIN PEVENTO  E ON E.CODCOLIGADA = V.CODCOLIGADA AND E.CODIGO = V.CODEVENTO
         WHERE V.CODCOLIGADA = D.CODCOLIGADA AND V.CHAPA = D.CHAPA
           AND V.ANOCOMP = D.ANOCOMP AND V.MESCOMP = D.MESCOMP
           AND V.NROPERIODO = D.NROPERIODO
           AND V.CODEVENTO <> '0102'
           AND E.INCDSR = 1);

PRINT '--- DSR sem base de calculo (sera removido) ---';
SELECT S.CHAPA, S.ANOCOMP, S.MESCOMP, S.NROPERIODO AS PER,
       CAST(F.VALOR AS decimal(10,2)) AS DSR_LANCADO
  FROM #semBase S
  JOIN PFFINANC F ON F.CODCOLIGADA = S.CODCOLIGADA AND F.CHAPA = S.CHAPA
                 AND F.ANOCOMP = S.ANOCOMP AND F.MESCOMP = S.MESCOMP
                 AND F.NROPERIODO = S.NROPERIODO AND F.CODEVENTO = '0102'
 ORDER BY S.CHAPA;

BEGIN TRANSACTION;

DELETE F
  FROM PFFINANC F
  JOIN #semBase S ON S.CODCOLIGADA = F.CODCOLIGADA AND S.CHAPA = F.CHAPA
                 AND S.ANOCOMP = F.ANOCOMP AND S.MESCOMP = F.MESCOMP
                 AND S.NROPERIODO = F.NROPERIODO
 WHERE F.CODEVENTO = '0102';
PRINT 'linhas removidas: ' + CAST(@@ROWCOUNT AS varchar);

PRINT '';
PRINT '--- DSR que permanece (tem base) ---';
SELECT F.CHAPA, CAST(F.VALOR AS decimal(10,2)) AS DSR,
       (SELECT COUNT(*) FROM PFFINANC V JOIN PEVENTO E ON E.CODCOLIGADA=V.CODCOLIGADA AND E.CODIGO=V.CODEVENTO
         WHERE V.CODCOLIGADA=@COL AND V.CHAPA=F.CHAPA AND V.ANOCOMP=F.ANOCOMP
           AND V.MESCOMP=F.MESCOMP AND V.NROPERIODO=F.NROPERIODO
           AND V.CODEVENTO<>'0102' AND E.INCDSR=1) AS eventos_base
  FROM PFFINANC F
 WHERE F.CODCOLIGADA=@COL AND F.ANOCOMP=2026 AND F.MESCOMP=12 AND F.CODEVENTO='0102'
 ORDER BY F.CHAPA;

PRINT '';
IF @COMMIT = 1
BEGIN
    COMMIT TRANSACTION;
    PRINT '>>> COMMIT — DSR sem base de calculo removido.';
END
ELSE
BEGIN
    ROLLBACK TRANSACTION;
    PRINT '>>> ROLLBACK — nada foi alterado.';
END
