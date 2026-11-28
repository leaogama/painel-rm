/* ============================================================================
   LIMPEZA — remove o cenário de teste 2027/01 da base RM_EXEMPLO2306
   ----------------------------------------------------------------------------
   Devolve a base ao estado em que estava antes de criar_cenario_2027_01.sql.

   Escopo é FECHADO de propósito: competência 2027/01 + as 11 chapas do cenário
   + a marca de controle 'ZZ'. Nunca `DELETE` por ano sozinho.

   COMO RODAR
     ensaio (padrão, mostra o que sairia):
        sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i limpar_cenario_2027_01.sql
     aplicar:
        sqlcmd -S localhost -U sa -P sa -d RM_EXEMPLO2306 -b -W -i limpar_cenario_2027_01.sql -v COMMIT=1
============================================================================ */

:setvar COMMIT 0
SET NOCOUNT ON;
SET XACT_ABORT ON;

DECLARE @COL smallint = 1, @ANO smallint = 2027, @MES smallint = 1, @PER smallint = 1,
        @MOTIVO varchar(2) = 'ZZ', @COMMIT bit = $(COMMIT);

PRINT '>>> MODO: ' + CASE WHEN @COMMIT = 1 THEN 'APLICAR (commit)' ELSE 'ENSAIO (rollback)' END;
PRINT '';

/* --------------------------------------------------------------------------
   CONTAGEM ANTES — prova do que existe e vai sair
-------------------------------------------------------------------------- */
PRINT '--- ANTES ---';
SELECT 'PFFINANC 2027/01' AS item, COUNT(*) AS linhas FROM PFFINANC
 WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER
UNION ALL SELECT 'AMOVFUNDIA marca 900xxx', COUNT(*) FROM AMOVFUNDIA
 WHERE CODCOLIGADA=@COL AND IDMOVTEMP BETWEEN 900001 AND 900099
UNION ALL SELECT 'PFPERFF 2027/01', COUNT(*) FROM PFPERFF
 WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER
UNION ALL SELECT 'PFHSTSAL motivo ZZ', COUNT(*) FROM PFHSTSAL WHERE CODCOLIGADA=@COL AND MOTIVO=@MOTIVO
UNION ALL SELECT 'PFUFERIASPER 00011', COUNT(*) FROM PFUFERIASPER
 WHERE CODCOLIGADA=@COL AND RTRIM(CHAPA)='00011' AND FIMPERAQUIS='2027-01-15'
UNION ALL SELECT 'PFUFERIAS 00011', COUNT(*) FROM PFUFERIAS
 WHERE CODCOLIGADA=@COL AND RTRIM(CHAPA)='00011' AND FIMPERAQUIS='2027-01-15'
UNION ALL SELECT 'PFUNC fora de 13200', COUNT(*) FROM PFUNC
 WHERE CODCOLIGADA=@COL AND JORNADAMENSAL <> 13200
   AND RTRIM(CHAPA) IN ('00001','00002','00004','00005','00006','00007',
                        '00008','00010','00011','00021','00036');

BEGIN TRANSACTION;

/* --------------------------------------------------------------------------
   APAGA — ordem inversa das FKs
-------------------------------------------------------------------------- */
DELETE FROM PFFINANC   WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER;
DELETE FROM AMOVFUNDIA WHERE CODCOLIGADA=@COL AND IDMOVTEMP BETWEEN 900001 AND 900099;
DELETE FROM PFHSTSAL   WHERE CODCOLIGADA=@COL AND MOTIVO=@MOTIVO;
DELETE FROM PFUFERIASPER WHERE CODCOLIGADA=@COL AND RTRIM(CHAPA)='00011' AND FIMPERAQUIS='2027-01-15';
DELETE FROM PFUFERIAS    WHERE CODCOLIGADA=@COL AND RTRIM(CHAPA)='00011' AND FIMPERAQUIS='2027-01-15';
DELETE FROM PFPERFF    WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER;
DELETE FROM PMOTMUDSAL WHERE CODCOLIGADA=@COL AND CODINTERNO=@MOTIVO;

/* --------------------------------------------------------------------------
   DEVOLVE O CADASTRO — 13200 min = 220 h (valor original dos 11)
   Só toca em quem estiver em 12600/10800; se estiver em outro valor, não mexe.
-------------------------------------------------------------------------- */
UPDATE PFUNC SET JORNADAMENSAL = 13200
 WHERE CODCOLIGADA=@COL AND JORNADAMENSAL IN (12600,10800)
   AND RTRIM(CHAPA) IN ('00001','00002','00004','00005','00006','00007',
                        '00008','00010','00011','00021','00036');
PRINT 'cadastro devolvido: ' + CAST(@@ROWCOUNT AS varchar) + ' funcionários para 220h';

/* --------------------------------------------------------------------------
   CONTAGEM DEPOIS — tem que ser tudo zero
-------------------------------------------------------------------------- */
PRINT '';
PRINT '--- DEPOIS (tudo deve ser 0) ---';
SELECT 'PFFINANC 2027/01' AS item, COUNT(*) AS linhas FROM PFFINANC
 WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER
UNION ALL SELECT 'AMOVFUNDIA marca 900xxx', COUNT(*) FROM AMOVFUNDIA
 WHERE CODCOLIGADA=@COL AND IDMOVTEMP BETWEEN 900001 AND 900099
UNION ALL SELECT 'PFPERFF 2027/01', COUNT(*) FROM PFPERFF
 WHERE CODCOLIGADA=@COL AND ANOCOMP=@ANO AND MESCOMP=@MES AND NROPERIODO=@PER
UNION ALL SELECT 'PFHSTSAL motivo ZZ', COUNT(*) FROM PFHSTSAL WHERE CODCOLIGADA=@COL AND MOTIVO=@MOTIVO
UNION ALL SELECT 'PFUFERIASPER 00011', COUNT(*) FROM PFUFERIASPER
 WHERE CODCOLIGADA=@COL AND RTRIM(CHAPA)='00011' AND FIMPERAQUIS='2027-01-15'
UNION ALL SELECT 'PFUFERIAS 00011', COUNT(*) FROM PFUFERIAS
 WHERE CODCOLIGADA=@COL AND RTRIM(CHAPA)='00011' AND FIMPERAQUIS='2027-01-15'
UNION ALL SELECT 'PFUNC fora de 13200', COUNT(*) FROM PFUNC
 WHERE CODCOLIGADA=@COL AND JORNADAMENSAL <> 13200
   AND RTRIM(CHAPA) IN ('00001','00002','00004','00005','00006','00007',
                        '00008','00010','00011','00021','00036');

PRINT '';
IF @COMMIT = 1
BEGIN
    COMMIT TRANSACTION;
    PRINT '>>> COMMIT — cenário removido e cadastro devolvido.';
END
ELSE
BEGIN
    ROLLBACK TRANSACTION;
    PRINT '>>> ROLLBACK — nada foi apagado. Use -v COMMIT=1 para aplicar.';
END
