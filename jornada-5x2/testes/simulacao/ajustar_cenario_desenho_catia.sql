/* ============================================================================
   AJUSTE DO CENÁRIO — desenho da Cátia
   ----------------------------------------------------------------------------
   O QUE ELA DEFINIU:
     "até o dia 15, os eventos permanecem os mesmos que existiam... depois do dia
      15, do dia 16 em diante, aí sim entraria o outro tipo de evento"

     1a quinzena (01-15/12): eventos TRADICIONAIS já existentes
         0082  HE 50%
         0083  HE 100%
         0155  Adicional noturno
         0102  DSR (tradicional)
     2a quinzena (16-31/12): eventos NOVOS com divisor 210 fixo
         9102  HE 50%   ÷210
         9104  HE 100%  ÷210
         9106  ADN      ÷210
         9108  DSR      ÷210

   POR QUE FUNCIONA
     Os eventos tradicionais têm CODIGOCALCULO = 0 e nenhuma fórmula: eles recebem
     o valor já apurado (integrador de ponto / lançamento). No momento em que a 1a
     quinzena é lançada, o cadastro ainda está em 220 — logo o valor apurado já sai
     dividido por 220. Não há o que corrigir no evento tradicional.

   O QUE ESTE SCRIPT FAZ
     Só troca o CÓDIGO de evento nas linhas já gravadas. Nenhum valor muda:
     o divisor de cada quinzena continua o mesmo (220 na A, 210 na B).

   COMO RODAR
     ensaio:  sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i ajustar_cenario_desenho_catia.sql -v COMMIT=0
     aplicar: sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i ajustar_cenario_desenho_catia.sql -v COMMIT=1
============================================================================ */

SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @COL smallint = 1, @ANO smallint = 2026, @MES smallint = 12, @PER smallint = 1,
        @COMMIT bit = $(COMMIT);

PRINT '>>> MODO: ' + CASE WHEN @COMMIT=1 THEN 'APLICAR (commit)' ELSE 'ENSAIO (rollback)' END;
PRINT '';

PRINT '--- ANTES: quantas linhas em cada codigo ---';
SELECT X.COD AS CODIGO, COUNT(*) AS linhas,
       CASE WHEN X.COD IN ('9101','9103','9105','9107') THEN '1a quinzena (a trocar)'
            ELSE '2a quinzena (mantem)' END AS OBS
  FROM (SELECT CODEVENTO AS COD FROM PFFINANC
         WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES
        UNION ALL
        SELECT CODEVE FROM AMOVFUNDIA
         WHERE CODCOLIGADA=@COL AND IDMOVTEMP BETWEEN 900001 AND 900099) X
 WHERE X.COD IN ('9101','9102','9103','9104','9105','9106','9107','9108')
 GROUP BY X.COD
 ORDER BY X.COD;

BEGIN TRANSACTION;

/* --------------------------------------------------------------------------
   1) PONTO — 1a quinzena volta aos eventos tradicionais
-------------------------------------------------------------------------- */
UPDATE AMOVFUNDIA SET CODEVE = '0082' WHERE CODCOLIGADA=@COL AND CODEVE='9101' AND IDMOVTEMP BETWEEN 900001 AND 900099;
PRINT 'ponto 9101 -> 0082 (HE 50% tradicional): ' + CAST(@@ROWCOUNT AS varchar);
UPDATE AMOVFUNDIA SET CODEVE = '0083' WHERE CODCOLIGADA=@COL AND CODEVE='9103' AND IDMOVTEMP BETWEEN 900001 AND 900099;
PRINT 'ponto 9103 -> 0083 (HE 100% tradicional): ' + CAST(@@ROWCOUNT AS varchar);
UPDATE AMOVFUNDIA SET CODEVE = '0155' WHERE CODCOLIGADA=@COL AND CODEVE='9105' AND IDMOVTEMP BETWEEN 900001 AND 900099;
PRINT 'ponto 9105 -> 0155 (ADN tradicional): ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   2) FICHA — 1a quinzena volta aos eventos tradicionais
      O VALOR não muda: já foi calculado com divisor 220.
-------------------------------------------------------------------------- */
UPDATE PFFINANC SET CODEVENTO = '0082' WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND CODEVENTO='9101';
PRINT 'ficha 9101 -> 0082: ' + CAST(@@ROWCOUNT AS varchar);
UPDATE PFFINANC SET CODEVENTO = '0083' WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND CODEVENTO='9103';
PRINT 'ficha 9103 -> 0083: ' + CAST(@@ROWCOUNT AS varchar);
UPDATE PFFINANC SET CODEVENTO = '0155' WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND CODEVENTO='9105';
PRINT 'ficha 9105 -> 0155: ' + CAST(@@ROWCOUNT AS varchar);
UPDATE PFFINANC SET CODEVENTO = '0102' WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND CODEVENTO='9107';
PRINT 'ficha 9107 -> 0102 (DSR 1a quinzena): ' + CAST(@@ROWCOUNT AS varchar);

/* --------------------------------------------------------------------------
   3) CONFERÊNCIA — o cenário no desenho da Cátia
-------------------------------------------------------------------------- */
PRINT '';
PRINT '--- 3) ficha de 12/2026 (1a quinzena = tradicional, 2a = 91xx) ---';
SELECT RTRIM(F.CHAPA) AS CHAPA, RTRIM(F.CODEVENTO) AS EVENTO, F.HORA AS MIN, F.VALOR,
       CASE WHEN F.CODEVENTO IN ('0082','0083','0155','0102') THEN 'tradicional (÷220)'
            WHEN F.CODEVENTO IN ('9102','9104','9106','9108') THEN 'novo (÷210)'
            ELSE '?' END AS ORIGEM
  FROM PFFINANC F
 WHERE F.CODCOLIGADA=@COL AND F.ANOCOMP=@ANO AND F.MESCOMP=@MES
 ORDER BY F.CHAPA, F.CODEVENTO;

PRINT '';
PRINT '--- ponto de 12/2026 ---';
SELECT RTRIM(CHAPA) AS CHAPA, CONVERT(varchar(10),DATA,103) AS DATA, RTRIM(CODEVE) AS EVENTO,
       NUMHORAS AS MIN, CASE WHEN DATA < '2026-12-16' THEN 'A (÷220)' ELSE 'B (÷210)' END AS PERIODO
  FROM AMOVFUNDIA
 WHERE CODCOLIGADA=@COL AND IDMOVTEMP BETWEEN 900001 AND 900099
 ORDER BY CHAPA, DATA;

PRINT '';
IF @COMMIT = 1
BEGIN
    COMMIT TRANSACTION;
    PRINT '>>> COMMIT — cenário ajustado ao desenho da Cátia.';
END
ELSE
BEGIN
    ROLLBACK TRANSACTION;
    PRINT '>>> ROLLBACK — nada foi alterado. Use -v COMMIT=1.';
END
